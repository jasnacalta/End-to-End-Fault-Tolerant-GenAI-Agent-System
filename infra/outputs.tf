output "api_app_url" {
  description = "Default URL of the deployed Mock Ticket API App Service."
  value       = azurerm_app_service.api_app.default_site_hostname
}

output "resource_group_name" {
  description = "Name of the resource group where the API is deployed."
  value       = azurerm_resource_group.rg.name
}
