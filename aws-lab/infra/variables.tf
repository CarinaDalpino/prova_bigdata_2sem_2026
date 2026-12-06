variable "aws_region" {
  description = "Regiao AWS do Learner Lab"
  type        = string
  default     = "us-east-1"
}

variable "project_prefix" {
  description = "Prefixo dos recursos do laboratorio"
  type        = string
  default     = "mercadofacil-lab"
}

variable "lab_role_arn" {
  description = "ARN da LabRole existente no AWS Academy Learner Lab"
  type        = string
}

variable "bucket_name" {
  description = "Nome do bucket S3 privado para raw, silver, gold e quarentena"
  type        = string
}

variable "script_s3_path" {
  description = "Caminho S3 do script PySpark do Glue ETL (ex.: s3://bucket/scripts/etl_job.py)"
  type        = string
}

variable "glue_worker_type" {
  description = "Tipo de worker do AWS Glue Job"
  type        = string
  default     = "G.1X"
}

variable "glue_number_of_workers" {
  description = "Quantidade de workers do AWS Glue Job"
  type        = number
  default     = 2
}
