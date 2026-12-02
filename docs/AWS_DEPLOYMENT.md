# AWS Deployment Guide (Free-Tier Friendly)

Do these steps yourself in the AWS Console. Doing it hands-on is what lets you
explain the project honestly in an interview. Region: pick one (e.g. `ap-south-1`
Mumbai) and use it everywhere.

> **Cost safety first:** AWS Free Tier covers this project for a new account, but
> set a **Budget alert** (Billing -> Budgets -> $1 limit) before starting, and do
> the **Cleanup** section when you are done.

## 1. S3 bucket
1. S3 -> Create bucket -> name e.g. `nitish-sales-analytics-<random>`; keep *Block all public access* ON.
2. Create folders: `raw/`, `processed/`, `athena/`, `athena-results/`.

## 2. IAM role for Lambda
IAM -> Roles -> Create role -> AWS service **Lambda** -> attach
`AWSLambdaBasicExecutionRole`, then add this inline policy (replace the bucket):

```json
{ "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject", "s3:PutObject"],
    "Resource": "arn:aws:s3:::YOUR-BUCKET/*" }] }
```

## 3. Lambda function
1. Package the code: from the project root run `zip -r lambda.zip src` (the `src/` folder must be at the zip root).
2. Lambda -> Create function -> Python 3.11 -> use the role above.
3. Upload `lambda.zip`. Set **Handler** to `src.lambda_handler.lambda_handler`.
4. Add the managed layer **AWSSDKPandas-Python311** (Layers -> Add a layer -> *AWS layers*). It provides pandas and numpy.
5. Configuration: Memory **512 MB**, Timeout **60 s**.
6. Add trigger: **S3** -> your bucket -> event *All object create events* -> prefix `raw/` -> suffix `.csv`.

## 4. Test the pipeline
1. Generate data locally: `python -m src.generate_data --rows 20000`
2. Upload `data/raw/orders.csv` to `s3://YOUR-BUCKET/raw/`.
3. Open **CloudWatch Logs** for the function: you should see "Read ... raw rows", "Removed N duplicate orders", etc.
4. Check `processed/` now contains 4 CSV files.

## 5. Query with Athena
1. Athena -> Settings -> set query result location to `s3://YOUR-BUCKET/athena-results/`.
2. Copy `processed/orders_clean.csv` into `athena/orders_clean/` (Athena reads a *folder*).
3. Run the statements in `sql/athena_queries.sql` (replace `YOUR-BUCKET`). Screenshot the results for your README.

## 6. Host the dashboard on EC2
1. EC2 -> Launch instance -> Amazon Linux 2023, `t3.micro` (or `t2.micro`), new key pair.
2. Attach an **IAM role** with `s3:GetObject` + `s3:ListBucket` on your bucket (Actions -> Security -> Modify IAM role).
3. Security group: allow SSH (22) and custom TCP **8501**, source **My IP** (do not open to the world).
4. SSH in, then:
```bash
sudo dnf install -y python3-pip git
git clone https://github.com/nitz0010/cloud-sales-analytics.git && cd cloud-sales-analytics
pip3 install -r requirements.txt
export DATA_PATH=s3://YOUR-BUCKET/processed
nohup streamlit run src/app.py --server.port 8501 --server.address 0.0.0.0 &
```
5. Open `http://<EC2-public-IP>:8501`. Take screenshots/GIF for the README.

## Cleanup (do this to avoid charges)
Stop/terminate the EC2 instance, delete the Lambda, empty and delete the S3 bucket, delete the Athena database. Keep screenshots in `docs/` so the project still looks great on GitHub.

## Troubleshooting
- *Lambda timeout / memory error*: raise memory to 1024 MB.
- *AccessDenied*: the role is missing the S3 permission or has the wrong bucket name.
- *Athena returns empty rows*: the table `LOCATION` must point at the folder, not the file.
- *Dashboard shows "Could not load data"*: the `DATA_PATH` is wrong or the EC2 role lacks S3 read.
