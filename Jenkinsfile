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
                            composeFile = 'docker_compose.qa.yml'
                            credentialId = 'qa_env'
                            break
                        default:
                            composeFile = 'docker-compose.yml'
                            credentialId = 'credential_id'
                    }
                    echo "docker-compose -f ${composeFile} build"
                    withCredentials([file(credentialsId: credentialId, variable: 'myenvfile')]) {
                        sh """
                            chmod +w \$myenvfile
                            cp \$myenvfile .env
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
