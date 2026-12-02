"""Tiny storage layer: the same code reads/writes local files or Amazon S3.

Paths starting with ``s3://`` go to S3 (needs boto3 + AWS credentials);
everything else is a normal local path. This lets you develop locally and
deploy to AWS without changing the pipeline code.
"""
import io
import os
import pandas as pd


def _split_s3(path: str):
    bucket, _, key = path[len("s3://"):].partition("/")
    return bucket, key


def read_csv(path: str, **kwargs) -> pd.DataFrame:
    if path.startswith("s3://"):
        import boto3
        bucket, key = _split_s3(path)
        body = boto3.client("s3").get_object(Bucket=bucket, Key=key)["Body"].read()
        return pd.read_csv(io.BytesIO(body), **kwargs)
    return pd.read_csv(path, **kwargs)


def write_csv(df: pd.DataFrame, path: str) -> None:
    if path.startswith("s3://"):
        import boto3
        bucket, key = _split_s3(path)
        boto3.client("s3").put_object(
            Bucket=bucket, Key=key, Body=df.to_csv(index=False).encode("utf-8")
        )
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    df.to_csv(path, index=False)
