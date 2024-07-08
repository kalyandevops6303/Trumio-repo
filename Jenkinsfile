pipeline {
    agent any

    parameters {
        choice(name: 'ENVIRONMENT', choices: ['dev', 'qa', 'prod'], description: 'Select deployment environment')
    }

    stages {
        stage('Deploy with Docker Compose') {
            steps {
                script {
                    def composeFile
                    def credentialId

                    // Docker Compose file & Credential ID based on selected environment
                    switch (params.ENVIRONMENT) {
                        case 'dev':
                            composeFile = 'docker-compose.dev.yml'
                            credentialId = 'user_service_env'
                            break
                        case 'qa':
                            composeFile = 'docker-compose.qa.yml'
                            credentialId = 'qa_env'
                            break
                        default:
                            composeFile = 'docker-compose.yml'
                            credentialId = 'credential_id'
                    }
                    echo "${composeFile}"
                    echo "${credentialId}"
                    withCredentials([file(credentialsId: credentialId, variable: 'envFile')]) {
                        sh """
                            chmod +w \$envFile
                            cp \$envFile .env                         
							sed -i "s/\${SERVICE_NAME}/${serviceName}/g" docker-compose.yml
							sed -i "s/\${SERVICE_PORT}/${servicePort}/g" docker-compose.yml
                            docker compose -f ${composeFile} build
                            docker compose -f ${composeFile} up -d
                        """
                        cleanWs()
                    }
                }
            }
        }
    }
}
