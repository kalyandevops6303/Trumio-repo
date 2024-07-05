pipeline {
    agent any
    
	environment {
        // Environment variables for dev
        DEV_SERVICE_NAME = 'user_management_dev'
        DEV_SERVICE_PORT = '4000'

        // Environment variables for qa
        QA_SERVICE_NAME = 'my-service-qa'
        QA_SERVICE_PORT = '14000'
    }
    stages {
        // stage('checkout'){
        //     steps{
        //         checkout scm
        //     }
        // }
		stage('Deploy to Dev') {
            when {
                branch 'dev-test' // Example: Deploy only on the develop branch
            }
            steps {
                script {
                    deployToEnvironment(DEV_SERVICE_NAME, DEV_SERVICE_PORT)
                }
            }
        }

        stage('Deploy to QA') {
            when {
                branch 'origin/jenkins_multi_env' // Example: Deploy only on the qa branch
            }
            steps {
                script {
                    deployToEnvironment(QA_SERVICE_NAME, QA_SERVICE_PORT)
                }
            }
        }
        stage('Build') {
            steps {
                
                
                withCredentials([file(credentialsId: 'user_service_env', variable: 'myenvfile')]) {
						sh '''
							cp $myenvfile .env							
							sed -i "s/\${SERVICE_NAME}/${serviceName}/g" docker-compose.yml
							sed -i "s/\${SERVICE_PORT}/${servicePort}/g" docker-compose.yml
							docker compose build
							docker-compose up -d
						'''
                        cleanWs()


                }
            }
        }
    }
}
