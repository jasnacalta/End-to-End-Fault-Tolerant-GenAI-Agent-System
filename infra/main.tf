terraform {
  required_version = ">= 1.0.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 3.0.0"
    }
  }
}

provider "azurerm" {
  features {}
}

# -----------------------------
# Resource Group
# -----------------------------

resource "azurerm_resource_group" "rg" {
  name     = "${var.project_name}-rg"
  location = var.location
}

# -----------------------------
# App Service Plan
# -----------------------------

resource "azurerm_app_service_plan" "app_plan" {
  name                = "${var.project_name}-asp"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name

  sku {
    tier = "Basic"
    size = "B1"
  }
}

# -----------------------------
# App Service (Web App)
# -----------------------------

resource "azurerm_app_service" "api_app" {
  name                = "${var.project_name}-app"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  app_service_plan_id = azurerm_app_service_plan.app_plan.id

  site_config {
    always_on = true
  }

  app_settings = {
    # Placeholder to indicate the API would be deployed here.
    "WEBSITE_RUN_FROM_PACKAGE" = "https://example.com/path/to/your/api/package.zip"
  }
}
