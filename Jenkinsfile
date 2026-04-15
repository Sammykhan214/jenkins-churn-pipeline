// ============================================
// DECLARATIVE PIPELINE - Main structure
// ============================================
// This file defines EVERY step Jenkins should run
// Think of it as a recipe that Jenkins follows exactly

pipeline {
    // ============================================
    // AGENT - Where this runs
    // ============================================
    // 'any' means run on any available Jenkins worker
    // In production, you'd specify 'agent { label 'gpu-node' }'
    agent any
    
    // ============================================
    // PARAMETERS - Make pipeline flexible
    // ============================================
    // These appear as form fields when you click "Build with Parameters"
    parameters {
        choice(
            name: 'MODEL_TYPE',
            choices: ['random_forest', 'logistic_regression'],
            description: 'Which algorithm to train'
        )
        booleanParam(
            name: 'DEPLOY_IF_PASSES',
            defaultValue: false,
            description: 'Automatically deploy if validation passes?'
        )
        string(
            name: 'DATA_VERSION',
            defaultValue: 'latest',
            description: 'Data version to use (latest, or specific date)'
        )
    }
    
    // ============================================
    // ENVIRONMENT - Variables available in all stages
    // ============================================
    environment {
        // Jenkins built-in variables
        BUILD_TIMESTAMP = sh(script: "date '+%Y%m%d_%H%M%S'", returnStdout: true).trim()
        MODEL_REGISTRY = "s3://my-models/churn-pipeline"
        
        // Credentials (stored securely in Jenkins)
        // You'll set this up in Jenkins → Manage Credentials
        SLACK_WEBHOOK = credentials('slack-webhook-url')
    }
    
    // ============================================
    // OPTIONS - Pipeline behavior settings
    // ============================================
    options {
        // Discard old builds to save disk space (keep last 10)
        buildDiscarder(logRotator(numToKeepStr: '10'))
        
        // Timeout entire pipeline after 1 hour
        timeout(time: 1, unit: 'HOURS')
        
        // Don't run concurrent builds of same pipeline
        disableConcurrentBuilds()
        
        // Send notifications for each build start/end
        timestamps()
        
        // Retry failed stages up to 2 times
        retry(2)
    }
    
    // ============================================
    // TRIGGERS - What starts this pipeline
    // ============================================
    triggers {
        // Cron syntax: minute hour day month weekday
        // Runs at 2 AM every Sunday
        cron('0 2 * * 0')
        
        // Trigger when changes are pushed to GitHub
        // Requires GitHub webhook configured
        pollSCM('* * * * *')
    }
    
    // ============================================
    // STAGES - The actual work (each stage is a step)
    // ============================================
    stages {
        
        // --------------------------------
        // Stage 1: Checkout Code
        // --------------------------------
        stage('Checkout Code') {
            steps {
                echo '📦 Pulling latest code from Git...'
                
                // Clean workspace ensures no leftover files
                cleanWs()
                
                // Checkout specific branch
                checkout scm: [
                    $class: 'GitSCM',
                    branches: [[name: '*/main']],
                    userRemoteConfigs: [[url: 'https://github.com/your-username/jenkins-churn-pipeline']]
                ], poll: true
                
                // Git metadata available after checkout
                echo "Building from commit: ${env.GIT_COMMIT}"
                echo "Branch: ${env.GIT_BRANCH}"
            }
        }
        
        // --------------------------------
        // Stage 2: Setup Environment
        // --------------------------------
        stage('Setup Environment') {
            steps {
                echo '🐍 Setting up Python environment...'
                
                // Install dependencies
                sh '''
                    python3 -m pip install --upgrade pip
                    pip3 install -r requirements.txt
                '''
                
                // Verify installation
                sh 'python3 -c "import sklearn; print(f\"Scikit-learn version: {sklearn.__version__}\")"'
            }
        }
        
        // --------------------------------
        // Stage 3: Generate/Download Data
        // --------------------------------
        stage('Prepare Data') {
            steps {
                echo '📊 Preparing training data...'
                
                // Generate fresh data for this build
                // In production, you'd download from data warehouse
                sh '''
                    python3 data/generate_data.py
                    echo "Data generated for build ${BUILD_NUMBER}"
                '''
                
                // Archive data for debugging (keeps 5 days)
                archiveArtifacts artifacts: 'data/churn_data.csv', fingerprint: true
            }
        }
        
        // --------------------------------
        // Stage 4: Train Model
        // --------------------------------
        stage('Train Model') {
            steps {
                echo '🤖 Training model...'
                
                // Pass parameters from Jenkins UI to training script
                sh """
                    python3 train.py \
                        --data-path data/churn_data.csv \
                        --model-path models/churn_model_${BUILD_NUMBER}.pkl
                """
                
                // Save model as artifact (accessible from Jenkins UI)
                archiveArtifacts artifacts: "models/churn_model_${BUILD_NUMBER}.pkl", fingerprint: true
                
                // Stash for use in later stages (faster than archiving)
                stash name: 'trained-model', includes: "models/churn_model_${BUILD_NUMBER}.pkl"
            }
            
            // Post-stage actions (runs after this stage completes)
            post {
                success {
                    echo '✅ Model training completed successfully'
                }
                failure {
                    echo '❌ Model training failed! Check logs above.'
                    // Send immediate alert
                    slackSend(
                        color: 'danger',
                        message: "Training FAILED for build ${env.BUILD_NUMBER}",
                        webhookUrl: env.SLACK_WEBHOOK
                    )
                }
            }
        }
        
        // --------------------------------
        // Stage 5: Validate Model (GATE)
        // --------------------------------
        stage('Validate Model') {
            steps {
                echo '🔍 Running validation tests...'
                
                // Run validation script - this will fail the build if thresholds not met
                sh '''
                    python3 validate.py
                '''
                
                // Parse validation results (example: read metrics file)
                script {
                    def metrics = readJSON file: 'metrics/latest_metrics.json'
                    echo "Validation metrics: ${metrics}"
                    
                    // Store metrics as environment variables for later stages
                    env.MODEL_ACCURACY = metrics.accuracy.toString()
                }
            }
            
            // Conditional execution: Only run if training succeeded
            when {
                expression { params.MODEL_TYPE == 'random_forest' }
            }
        }
        
        // --------------------------------
        // Stage 6: Model Comparison (A/B Testing)
        // --------------------------------
        stage('Compare with Production') {
            steps {
                echo '📊 Comparing with production model...'
                
                script {
                    // This would download current production model and compare metrics
                    // For demo, we'll simulate
                    def current_best_accuracy = 0.78
                    def new_accuracy = env.MODEL_ACCURACY.toFloat()
                    
                    if (new_accuracy > current_best_accuracy) {
                        echo "✅ New model (${new_accuracy}) beats current (${current_best_accuracy})"
                        env.SHOULD_DEPLOY = 'true'
                    } else {
                        echo "⚠️ New model (${new_accuracy}) does NOT beat current (${current_best_accuracy})"
                        env.SHOULD_DEPLOY = 'false'
                    }
                }
            }
            
            when {
                expression { params.DEPLOY_IF_PASSES == true }
            }
        }
        
        // --------------------------------
        // Stage 7: Deploy (Manual Approval Required)
        // --------------------------------
        stage('Deploy Model') {
            steps {
                // INPUT step pauses pipeline until human approves
                input(
                    message: "Deploy model ${env.BUILD_NUMBER} to production?",
                    ok: "Deploy",
                    parameters: [
                        string(
                            name: 'DEPLOY_ENV',
                            defaultValue: 'staging',
                            description: 'Environment to deploy to'
                        )
                    ]
                )
                
                echo '🚀 Deploying model...'
                
                // Simulate deployment
                sh """
                    echo "Deploying model models/churn_model_${BUILD_NUMBER}.pkl"
                    echo "Model accuracy: ${env.MODEL_ACCURACY}"
                    echo "Deployment complete at \$(date)"
                """
                
                // Record deployment metadata
                writeFile file: 'deployment_info.txt', text: """
                    Build: ${env.BUILD_NUMBER}
                    Model: churn_model_${BUILD_NUMBER}.pkl
                    Accuracy: ${env.MODEL_ACCURACY}
                    Deployed by: ${env.BUILD_USER_ID}
                    Timestamp: ${env.BUILD_TIMESTAMP}
                """
                archiveArtifacts artifacts: 'deployment_info.txt'
            }
            
            when {
                expression { env.SHOULD_DEPLOY == 'true' }
                expression { params.DEPLOY_IF_PASSES == true }
            }
        }
    }
    
    // ============================================
    // POST - Runs after ALL stages complete
    // ============================================
    post {
        // Always runs regardless of success/failure
        always {
            echo '📝 Pipeline execution finished'
            
            // Clean up workspace to save disk space
            cleanWs()
            
            // Send notification to Slack
            script {
                def status = currentBuild.result ?: 'SUCCESS'
                def color = status == 'SUCCESS' ? 'good' : 'danger'
                slackSend(
                    color: color,
                    message: "Build ${env.BUILD_NUMBER} - ${status}\nAccuracy: ${env.MODEL_ACCURACY}\nView at: ${env.BUILD_URL}",
                    webhookUrl: env.SLACK_WEBHOOK
                )
            }
        }
        
        // Only if build succeeded
        success {
            echo '🎉 All stages passed! Pipeline successful.'
            
            // Archive all metrics for historical tracking
            archiveArtifacts artifacts: 'metrics/*.json'
            
            // Generate HTML report (example)
            publishHTML([
                reportDir: 'metrics',
                reportFiles: 'training_report.html',
                reportName: 'Model Training Report'
            ])
        }
        
        // Only if build failed
        failure {
            echo '💥 Pipeline failed! Check the error above.'
            
            // Send email notification
            emailext(
                to: 'ml-team@company.com',
                subject: "Jenkins Build ${env.BUILD_NUMBER} Failed",
                body: "Build ${env.BUILD_NUMBER} failed. Check logs at ${env.BUILD_URL}"
            )
        }
        
        // Only if build was unstable (some tests failed but build completed)
        unstable {
            echo '⚠️ Pipeline is unstable (some validations failed but deployment proceeded)'
        }
        
        // Cleanup after build
        cleanup {
            echo '🧹 Cleaning up temporary files...'
            sh 'rm -rf /tmp/jenkins-*'
        }
    }
}