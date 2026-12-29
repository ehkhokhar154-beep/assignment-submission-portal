pipeline {
    agent { label 'docker' }

    environment {
        IMAGE_NAME = "assignment-portal"
        PORTAL_URL = "http://localhost:5000/health"
        DOCKER_HOST = "npipe:////./pipe/dockerDesktopLinuxEngine"
        DOCKER_CONFIG = "C:\\Users\\Dell 8th\\.docker"
        PATH = "C:\\Users\\Dell 8th\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin;${env.PATH}"
    }

    stages {
        stage('Check Docker Tools') {
            steps {
                powershell '''
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                powershell '''
                    $sha = (git rev-parse --short HEAD).Trim()
                    $env:IMAGE_TAG = "${env:BUILD_NUMBER}-${sha}"
                    Write-Output "Building ${env:IMAGE_NAME}:${env:IMAGE_TAG}"
                    docker build -t "${env:IMAGE_NAME}:${env:BUILD_NUMBER}" -t "${env:IMAGE_NAME}:${sha}" .
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                powershell '''
                    New-Item -ItemType Directory -Force -Path "${env:WORKSPACE}\\test-results" | Out-Null
                    $cname = "portal-docker-test-${env:BUILD_NUMBER}"
                    try {
                        docker run --name $cname -v "${env:WORKSPACE}\\test-results:/results" "${env:IMAGE_NAME}:${env:BUILD_NUMBER}" pytest -v --junitxml=/results/docker-junit.xml
                        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                    } finally {
                        docker rm -f $cname 2>$null | Out-Null
                    }
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                powershell '''
                    New-Item -ItemType Directory -Force -Path "${env:WORKSPACE}\\test-results" | Out-Null
                    $cname = "portal-compose-test-${env:BUILD_NUMBER}"
                    try {
                        docker compose run --name $cname -v "${env:WORKSPACE}\\test-results:/results" test pytest -v --junitxml=/results/compose-junit.xml
                        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                    } finally {
                        docker rm -f $cname 2>$null | Out-Null
                        docker compose rm -f test 2>$null | Out-Null
                    }
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    powershell '''
                        $sha = (git rev-parse --short HEAD).Trim()
                        $repoImage = "${env:DOCKER_USER}/assignment-submission-portal"
                        $tmpCfg = Join-Path $env:WORKSPACE ".docker_tmp_${env:BUILD_NUMBER}"
                        New-Item -ItemType Directory -Force -Path $tmpCfg | Out-Null
                        $env:DOCKER_CONFIG = $tmpCfg
                        try {
                            $env:DOCKER_PASS | docker login -u $env:DOCKER_USER --password-stdin
                            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                            docker tag "${env:IMAGE_NAME}:${env:BUILD_NUMBER}" "${repoImage}:${sha}"
                            docker tag "${env:IMAGE_NAME}:${env:BUILD_NUMBER}" "${repoImage}:latest"
                            docker push "${repoImage}:${sha}"
                            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                            docker push "${repoImage}:latest"
                            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                            Write-Output "Docker Hub Image URL: https://hub.docker.com/r/${env:DOCKER_USER}/assignment-submission-portal/tags"
                        } finally {
                            docker logout 2>$null | Out-Null
                            Remove-Item -Recurse -Force $tmpCfg 2>$null
                        }
                    '''
                }
            }
        }

        stage('Deploy') {
            steps {
                powershell '''
                    docker compose up -d --build portal
                    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                    docker compose ps portal
                '''
            }
        }

        stage('Health Check') {
            steps {
                powershell '''
                    $healthy = $false
                    for ($i = 1; $i -le 15; $i++) {
                        $status = (docker inspect --format="{{.State.Health.Status}}" assignment-portal 2>$null).Trim()
                        Write-Output "Attempt $i - Container health status: $status"
                        if ($status -eq "healthy") {
                            try {
                                $resp = Invoke-WebRequest -Uri $env:PORTAL_URL -UseBasicParsing -TimeoutSec 5
                                if ($resp.StatusCode -eq 200) {
                                    Write-Output "HTTP Health Check PASSED ($($resp.StatusCode)): $($resp.Content)"
                                    $healthy = $true
                                    break
                                }
                            } catch {
                                Write-Output "HTTP request failed: $_"
                            }
                        }
                        Start-Sleep -Seconds 3
                    }
                    if (-not $healthy) {
                        Write-Error "Deployment health check failed!"
                        exit 1
                    }
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-results/*.xml'
            powershell '''
                docker rm -f "portal-docker-test-${env:BUILD_NUMBER}" 2>$null
                docker rm -f "portal-compose-test-${env:BUILD_NUMBER}" 2>$null
                exit 0
            '''
        }
    }
}
