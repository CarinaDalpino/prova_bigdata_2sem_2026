output "bucket_name" {
  description = "Nome do bucket S3 criado via CloudFormation"
  value       = var.bucket_name
}

output "glue_database_name" {
  description = "Nome do banco no AWS Glue Data Catalog"
  value       = aws_glue_catalog_database.mercadofacil_db.name
}

output "glue_job_name" {
  description = "Nome do AWS Glue Job"
  value       = aws_glue_job.etl_job.name
}

output "glue_crawler_name" {
  description = "Nome do AWS Glue Crawler apontando para gold"
  value       = aws_glue_crawler.gold_crawler.name
}
