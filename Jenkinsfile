pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    environment {
        CLIENT_ID = credentials('env_client_id')
        CLIENT_SECRET = credentials('env_client_secret')
        TENANT_ID = credentials('env_tenant_id')
        SITENAME = 'Trumio-env'
        SITE_ID = 'trumio.sharepoint.com,0702a39f-d261-4be5-b3d4-76525995bc85,b3578a0e-9132-47da-bf61-cc572bf23ced'
    }

    parameters {
        choice(name: 'ENVIRONMENT', choices: ['qa','dev','tru-dev', 'tru-qa'], description: 'Select deployment environment')
	//gitParameter(name: 'BRANCH', type: 'PT_BRANCH', description: 'Select Git branch for deployment')
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    // Determine which branch to check out based on the environment
                    def branchToCheckout = params.BRANCH // Default to user-selected branch
                    if (params.ENVIRONMENT == 'tru-qa') {
                        branchToCheckout = 'origin/tru-dev' // Override for tru-qa environment
                    }
                    echo "Checking out branch: ${branchToCheckout} for environment: ${params.ENVIRONMENT}"
                    checkout([$class: 'GitSCM',
                        branches: [[name: "${branchToCheckout}"]],
                        // userRemoteConfigs: [[url: repoUrl, credentialsId: 'github_access']]
                    ])
                }
            }
        }

        stage('Get SharePoint Access Token') {
            steps {
                script {
                    def filename
                    switch (params.ENVIRONMENT) {
                        case 'dev':
                            filename = '/Dev/cm-dev/env-dev.txt'
                            break
                        case 'qa':
                            filename = '/QA/cm-qa/env-qa.txt'
                            break
                        case 'qa-auto':
                            filename = '/QA-auto/env-qa-auto.txt'
                            break
                        case 'tru-dev':
                            filename = '/Dev/cm-tru-dev/env-tru-dev.txt'
                            break
			case 'tru-qa':
                            filename = '/QA/cm-tru-qa/env-tru-qa.txt'
                            break

                        default:
                            error("Unknown environment: ${params.ENVIRONMENT}")
                    }
                    env.FILENAME = filename
                    def response = sh(script: """
                        curl -X POST -H "Content-Type: application/x-www-form-urlencoded" \
                        -d "client_id=${CLIENT_ID}&client_secret=${CLIENT_SECRET}&grant_type=client_credentials&resource=https://graph.microsoft.com" \
                        "https://login.microsoftonline.com/${TENANT_ID}/oauth2/token"
                    """, returnStdout: true).trim()
                    env.TOKEN = sh(script: "echo '${response}' | jq -r '.access_token'", returnStdout: true).trim()
                }
            }
        }

        stage('Fetch Download URL from SharePoint') {
            steps {
                script {
                    def fileResponse = sh(script: """
                        curl -H "Authorization: Bearer ${env.TOKEN}" \
                        "https://graph.microsoft.com/v1.0/sites/${env.SITE_ID}/drive/root:${env.FILENAME}"
                    """, returnStdout: true).trim()
                    env.DOWNLOAD_URL = sh(script: "echo '${fileResponse}' | jq -r '.\"@microsoft.graph.downloadUrl\"'", returnStdout: true).trim()
                }
            }
        }

        stage('Display Download URL') {
            steps {
                echo "Download URL: ${env.DOWNLOAD_URL}"
            }
        }

        stage('Download File from SharePoint') {
            steps {
                script {
                    if (!env.DOWNLOAD_URL) {
                        error("Error: Download URL is empty")
                    }
                    sh "curl -L '${env.DOWNLOAD_URL}' --output env-${params.ENVIRONMENT}.txt"
                }
            }
        }

        stage('Archive the File') {
            steps {
                archiveArtifacts artifacts: "env-${params.ENVIRONMENT}.txt", allowEmptyArchive: false
            }
        }

        stage('Deploy with Docker Compose') {
            steps {
                script {
                    def composeFile
                    def serviceName
                    def servicePort
                    def targetPort

                    switch (params.ENVIRONMENT) {
                        case 'dev':
                            composeFile = 'docker-compose.dev.yml'
                            serviceName = 'dev'
                            servicePort = '4000'
                            targetPort = '4000'
                            break
                        case 'qa':
                            composeFile = 'docker-compose.qa.yml'
                            serviceName = 'qa'
                            servicePort = '9001'
                            targetPort = '9001'
                            break
                        case 'qa-auto':
                            composeFile = 'docker-compose.qa-auto.yml'
                            serviceName = 'qa-auto'
                            servicePort = '7001'
                            targetPort = '7001'
                            break
                        case 'tru-dev':
                            composeFile = 'docker-compose.yml'
                            serviceName = 'tru-dev'
                            servicePort = '4101'
                            targetPort = '4101'
                            break
                        case 'tru-qa':
                            composeFile = 'docker-compose.tru-qa.yml'
                            serviceName = 'tru-qa'
                            servicePort = '9101'
                            targetPort = '9101'
                            break
                        default:
                            composeFile = 'docker-compose.yml'
                    }

                    echo composefile = "${composeFile}"
                    echo servicename = "${serviceName}"
                    echo serviceport = "${servicePort}"
                    echo targetport  = "${targetPort}"
                    echo envfile = "${env.FILENAME}"

                    // Consuming downloaded environment file for Docker Compose
                    sh """
                            cp env-${params.ENVIRONMENT}.txt .env
                            ls -lrt .env
			    sed -i "s/{SERVICE_NAME}/${serviceName}/g" docker-compose.yml
			    sed -i "s/{SERVICE_PORT}/${servicePort}/g" docker-compose.yml
       			    sed -i "s/{TARGET_PORT}/${targetPort}/g" docker-compose.yml
	             	    sed -i "s/4000/${targetPort}/g" Dockerfile
                            docker compose build
                            docker compose up -d
                     """
                    cleanWs()
                }
            }
        }
    }
 post {
    always {
        script {
            def paramsSubtitle = "Build with parameters:"
            def paramsSummary = """
                JOB_NAME=${env.JOB_NAME}
                ENVIRONMENT=${params.ENVIRONMENT}
                BRANCH=${params.BRANCH}
            """.stripIndent().trim()

            currentBuild.description = "${paramsSubtitle}\n${paramsSummary}"
        }
     }
  }
}
