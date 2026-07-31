# Terraform using the Docker provider: same workflow (init/plan/apply) and
# same HCL language you'd use against AWS/GCP, without needing a cloud
# account. In production, this same file would be replaced with
# aws_ecs_service, aws_eks_cluster, google_container_cluster resources, etc.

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
  name = "redis:7.4.0-alpine3.20"
}

resource "docker_container" "redis" {
  name  = "tf-game-redis"
  image = docker_image.redis.image_id
  networks_advanced {
    name = docker_network.game_net.name
  }
}

resource "docker_image" "game_api" {
  name         = "game-server-ops:1.0.0"
  keep_locally = true
  # Note: instead of having Terraform build the image (build{}), we reuse
  # the image already built with `docker build`. The kreuzwerker/docker
  # provider has a known bug with the legacy builder on recent Docker
  # Desktop versions. In production, this step would normally be done by
  # the CI/CD pipeline (docker build + push to a registry), and Terraform
  # would only reference the already-published image — this is exactly
  # that same pattern.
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