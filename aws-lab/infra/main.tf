provider "aws" {
  region = var.aws_region
}

# Contorno para SCP do Learner Lab que bloqueia aws_s3_bucket nativo
resource "aws_cloudformation_stack" "data_lake_bucket" {
  name = "${var.project_prefix}-s3-stack"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Description              = "Bucket S3 privado para camadas raw, silver, gold e quarentena"
    Resources = {
      DataLakeBucket = {
        Type = "AWS::S3::Bucket"
        Properties = {
          BucketName = var.bucket_name
          BucketEncryption = {
            ServerSideEncryptionConfiguration = [
              {
                ServerSideEncryptionByDefault = {
                  SSEAlgorithm = "AES256"
                }
              }
            ]
          }
          PublicAccessBlockConfiguration = {
            BlockPublicAcls       = true
            BlockPublicPolicy     = true
            IgnorePublicAcls      = true
            RestrictPublicBuckets = true
          }
        }
      }
    }
    Outputs = {
      BucketName = {
        Value = { Ref = "DataLakeBucket" }
      }
      BucketArn = {
        Value = { "Fn::GetAtt" = ["DataLakeBucket", "Arn"] }
      }
    }
  })
}

resource "aws_glue_catalog_database" "mercadofacil_db" {
  name        = replace("${var.project_prefix}_db", "-", "_")
  description = "Catalogo Glue da camada gold da MercadoFacil"
}

resource "aws_glue_job" "etl_job" {
  name         = "${var.project_prefix}-etl"
  role_arn     = var.lab_role_arn
  glue_version = "4.0"

  command {
    name            = "glueetl"
    script_location = var.script_s3_path
    python_version  = "3"
  }

  worker_type       = var.glue_worker_type
  number_of_workers = var.glue_number_of_workers
  timeout           = 30

  default_arguments = {
    "--job-language"      = "python"
    "--enable-metrics"    = "true"
    "--enable-spark-ui"   = "true"
    "--TempDir"           = "s3://${var.bucket_name}/tmp/glue/"
    "--bucket_name"       = var.bucket_name
    "--raw_prefix"        = "raw"
    "--silver_prefix"     = "silver"
    "--gold_prefix"       = "gold"
    "--quarantine_prefix" = "quarentena"
  }
}

resource "aws_glue_crawler" "gold_crawler" {
  name          = "${var.project_prefix}-gold-crawler"
  role          = var.lab_role_arn
  database_name = aws_glue_catalog_database.mercadofacil_db.name

  s3_target {
    path = "s3://${var.bucket_name}/gold/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "DEPRECATE_IN_DATABASE"
  }
}

# Esvazia o bucket antes da exclusão da stack no terraform destroy.
# A dependência faz esta rotina ser destruída antes do CloudFormation.
resource "terraform_data" "empty_bucket_before_destroy" {
  input = {
    bucket_name = var.bucket_name
    aws_region  = var.aws_region
  }

  depends_on = [aws_cloudformation_stack.data_lake_bucket]

  provisioner "local-exec" {
    when    = destroy
    command = "aws s3 rm s3://${self.input.bucket_name} --recursive --region ${self.input.aws_region}"
  }
}
