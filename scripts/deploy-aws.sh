#!/bin/bash
# Deployment script for AWS ECS

set -e

# Configuration
AWS_REGION="us-east-1"
ECR_REPOSITORY_NAME="summonmind-validator"
STACK_NAME="summonmind-validator-stack"
IMAGE_TAG="latest"

# Directory setup
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
ROOT_DIR="$SCRIPT_DIR/.."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting AWS ECS Deployment...${NC}"

# Step 1: Get AWS Account ID
echo -e "\n${YELLOW}Step 1: Getting AWS Account ID...${NC}"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: $AWS_ACCOUNT_ID"

# Step 2: Create ECR Repository (if not exists)
echo -e "\n${YELLOW}Step 2: Creating ECR Repository...${NC}"
aws ecr describe-repositories --repository-names $ECR_REPOSITORY_NAME --region $AWS_REGION 2>/dev/null || \
  aws ecr create-repository --repository-name $ECR_REPOSITORY_NAME --region $AWS_REGION

ECR_URI="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY_NAME"
echo "ECR Repository URI: $ECR_URI"

# Step 3: Login to ECR
echo -e "\n${YELLOW}Step 3: Logging in to ECR...${NC}"
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_URI

# Step 4: Build Docker Image
echo -e "\n${YELLOW}Step 4: Building Docker Image...${NC}"
docker build -t $ECR_REPOSITORY_NAME:$IMAGE_TAG "$ROOT_DIR"

# Step 5: Tag Docker Image
echo -e "\n${YELLOW}Step 5: Tagging Docker Image...${NC}"
docker tag $ECR_REPOSITORY_NAME:$IMAGE_TAG $ECR_URI:$IMAGE_TAG

# Step 6: Push to ECR
echo -e "\n${YELLOW}Step 6: Pushing to ECR...${NC}"
docker push $ECR_URI:$IMAGE_TAG

# Step 7: Deploy CloudFormation Stack
echo -e "\n${YELLOW}Step 7: Deploying CloudFormation Stack...${NC}"
aws cloudformation deploy \
  --template-file "$ROOT_DIR/infra/cloudformation-ecs.yaml" \
  --stack-name $STACK_NAME \
  --parameter-overrides ImageUri=$ECR_URI:$IMAGE_TAG \
  --capabilities CAPABILITY_IAM \
  --region $AWS_REGION

# Step 8: Get Load Balancer URL
echo -e "\n${YELLOW}Step 8: Getting Load Balancer URL...${NC}"
ALB_URL=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME \
  --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerURL'].OutputValue" \
  --output text \
  --region $AWS_REGION)

echo -e "\n${GREEN}Deployment Complete!${NC}"
echo -e "${GREEN}Application URL: $ALB_URL${NC}"
echo -e "\nTest your API:"
echo -e "curl $ALB_URL/"
