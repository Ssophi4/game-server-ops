# Terraform con el provider de Docker: mismo flujo (init/plan/apply) y mismo
# lenguaje HCL que usarías contra AWS/GCP, pero sin necesitar una cuenta cloud.
# En producción, este mismo archivo se reemplazaría por recursos aws_ecs_service,
# aws_eks_cluster, google_container_cluster, etc.

terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

resource "docker_network" "game_net" {
  name = "game-server-net"
}

resource "docker_image" "redis" {
  name = "redis:7-alpine"
}

resource "docker_container" "redis" {
  name  = "tf-game-redis"
  image = docker_image.redis.image_id
  networks_advanced {
    name = docker_network.game_net.name
  }
}

resource "docker_image" "game_api" {
  name = "game-server-ops:latest"
  build {
    context = ".."
  }
}

resource "docker_container" "game_api" {
  name  = "tf-game-api"
  image = docker_image.game_api.image_id
  ports {
    internal = 8000
    external = 8000
  }
  env = [
    "REDIS_HOST=tf-game-redis",
    "REDIS_PORT=6379",
  ]
  networks_advanced {
    name = docker_network.game_net.name
  }
  depends_on = [docker_container.redis]
}

output "api_url" {
  value = "http://localhost:8000"
}
