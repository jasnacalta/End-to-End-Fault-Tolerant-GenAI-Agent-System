variable "location" {
  description = "Azure region where resources will be created."
  type        = string
  default     = "westeurope"
}

variable "project_name" {
  description = "Base name used for resource naming."
  type        = string
  default     = "genai-ticket-api"
}
