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
                    
                    // Determine which Docker Compose file to use based on selected environment
                    switch (params.ENVIRONMENT) {
                        case 'dev':
                            env.composeFile = 'docker-compose.dev.yml'
                            break
                        case 'qa':
                            env.composeFile = 'docker_compose.qa.yml'
                            break
                        default:
                            env.composeFile = 'docker-compose.yml'
                    }
		    echo "docker-compose -f ${env.composeFile} build"
		    withCredentials([file(credentialsId: 'user_service_env', variable: 'myenvfile')]) {
				sh '''
    					chmod +w $myenvfile
					cp $myenvfile .env							
					docker-compose -f ${env.composeFile} build
					docker-compose -f ${env.composeFile} up -d
				'''
				cleanWs()
                }
            }
        }
    }

    }
}

