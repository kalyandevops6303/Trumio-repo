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
          		    withCredentials([file(credentialsId: 'user_service_env', variable: 'myenvfile')]) {
				sh '''
    					chmod +w $myenvfile
					cp $myenvfile .env							
					docker-compose -f docker-compose.dev.yml build
					docker-compose -f docker-compose.dev.yml up -d
				'''
				cleanWs()
                		}
                            break
                        case 'qa':
			    withCredentials([file(credentialsId: 'user_service_env', variable: 'myenvfile')]) {
				sh '''
    					chmod +w $myenvfile
					cp $myenvfile .env							
					docker-compose -f docker_compose.qa.yml build
					docker-compose -f docker_compose.qa.yml up -d
				'''
				cleanWs()
                		}
                            break
                        default:
                            env.composeFile = 'docker-compose.yml'
                    }
		    echo "docker-compose -f ${env.composeFile} build"

            }
        }
    }

    }
}

