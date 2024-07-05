pipeline {
    agent any
    
	environment {
        // Environment variables for dev
        DEV_SERVICE_NAME = 'user_management_dev'
        DEV_SERVICE_PORT = '4000'

        // Environment variables for qa
        QA_SERVICE_NAME = 'user_management_qa'
        QA_SERVICE_PORT = '14000'
    }
   parameters {
        choice(name: 'ENVIRONMENT', choices: ['dev', 'qa', 'prod'], description: 'Select deployment environment')
    }

               stages {
        stage('Deploy with Docker Compose') {
            steps {
                script {
                    def composeFile
                    
                    // Determine which Docker Compose file to use based on selected environment
                    switch (params.ENVIRONMENT) {
                        case 'dev':
                            composeFile = 'docker-compose.dev.yml'
                            break
                        case 'staging':
                            composeFile = 'docker_compose_qa.yml'
                            break
                        default:
                            composeFile = 'docker-compose.qa.yml'
                    }
		    withCredentials([file(credentialsId: 'user_service_env', variable: 'myenvfile')]) {
				sh '''
    					chmod +w $myenvfile
					cp $myenvfile .env							
					docker compose -f ${composeFile} build
					docker-compose -f ${composeFile} up -d
				'''
				cleanWs()
                }
            }
        }
    }

    }
}

