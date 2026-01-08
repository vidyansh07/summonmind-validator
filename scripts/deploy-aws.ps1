# PowerShell Deployment Script for AWS ECS

$ErrorActionPreference = "Stop"

# Configuration
$AWS_REGION = "us-east-1"
$ECR_REPOSITORY_NAME = "summonmind-validator"
$STACK_NAME = "summonmind-validator-stack"
$IMAGE_TAG = "latest"

# Directory setup
$ScriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootPath = Join-Path $ScriptPath ".."

Write-Host "`nStarting AWS ECS Deployment...`n" -ForegroundColor Green

# Step 1: Get AWS Account ID
Write-Host "Step 1: Getting AWS Account ID..." -ForegroundColor Yellow
$AWS_ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text)
Write-Host "AWS Account ID: $AWS_ACCOUNT_ID"

# Step 2: Create ECR Repository (if not exists)
Write-Host "`nStep 2: Creating ECR Repository..." -ForegroundColor Yellow
try {
    aws ecr describe-repositories --repository-names $ECR_REPOSITORY_NAME --region $AWS_REGION 2>$null
} catch {
    aws ecr create-repository --repository-name $ECR_REPOSITORY_NAME --region $AWS_REGION
}

$ECR_URI = "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY_NAME"
Write-Host "ECR Repository URI: $ECR_URI"

# Step 3: Login to ECR
Write-Host "`nStep 3: Logging in to ECR...${NC}" -ForegroundColor Yellow
(aws ecr get-login-password --region $AWS_REGION) | docker login --username AWS --password-stdin $ECR_URI

# Step 4: Build Docker Image
Write-Host "`nStep 4: Building Docker Image...${NC}" -ForegroundColor Yellow
docker build -t ${ECR_REPOSITORY_NAME}:${IMAGE_TAG} $RootPath

# Step 5: Tag Docker Image
Write-Host "`nStep 5: Tagging Docker Image...${NC}" -ForegroundColor Yellow
docker tag ${ECR_REPOSITORY_NAME}:${IMAGE_TAG} ${ECR_URI}:${IMAGE_TAG}

# Step 6: Push to ECR
Write-Host "`nStep 6: Pushing to ECR...${NC}" -ForegroundColor Yellow
docker push ${ECR_URI}:${IMAGE_TAG}

# Step 7: Deploy CloudFormation Stack
Write-Host "`nStep 7: Deploying CloudFormation Stack...${NC}" -ForegroundColor Yellow
aws cloudformation deploy `
  --template-file (Join-Path $RootPath "infra/cloudformation-ecs.yaml") `
  --stack-name $STACK_NAME `
  --parameter-overrides ImageUri=${ECR_URI}:${IMAGE_TAG} `
  --capabilities CAPABILITY_IAM `
  --region $AWS_REGION

# Step 8: Get Load Balancer URL
Write-Host "`nStep 8: Getting Load Balancer URL...${NC}" -ForegroundColor Yellow
$ALB_URL = (aws cloudformation describe-stacks `
  --stack-name $STACK_NAME `
  --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerURL'].OutputValue" `
  --output text `
  --region $AWS_REGION)

Write-Host "`nDeployment Complete!" -ForegroundColor Green
Write-Host "Application URL: $ALB_URL" -ForegroundColor Green
Write-Host "`nTest your API:"
Write-Host "curl $ALB_URL/"
