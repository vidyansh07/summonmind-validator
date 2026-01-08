# AWS Deployment Guide

## Overview

This guide covers deploying the SummonMind Validator API to AWS using ECS Fargate with Application Load Balancer.

## Prerequisites

Before deploying, ensure you have:

1. **AWS CLI** installed and configured
   ```powershell
   aws --version
   aws configure
   ```

2. **Docker Desktop** installed and running
   ```powershell
   docker --version
   ```

3. **AWS Account** with appropriate permissions:
   - ECR (Elastic Container Registry)
   - ECS (Elastic Container Service)
   - CloudFormation
   - VPC, EC2, IAM, CloudWatch

4. **Git** (optional, for version control)

## Deployment Options

### Option 1: Automated Deployment (Recommended)

#### For PowerShell (Windows)

```powershell
# Navigate to project directory
cd c:\Assignment

# Run the deployment script
.\deploy-aws.ps1
```

#### For Bash (Linux/Mac/WSL)

```bash
# Navigate to project directory
cd /mnt/c/Assignment

# Make script executable
chmod +x deploy-aws.sh

# Run the deployment script
./deploy-aws.sh
```

The script will:
1. ✅ Get your AWS account ID
2. ✅ Create ECR repository
3. ✅ Build Docker image
4. ✅ Push image to ECR
5. ✅ Deploy CloudFormation stack
6. ✅ Output the application URL

**Deployment time:** ~10-15 minutes

### Option 2: Manual Deployment

#### Step 1: Create ECR Repository

```powershell
# Set variables
$AWS_REGION = "us-east-1"
$ECR_REPO = "summonmind-validator"

# Create ECR repository
aws ecr create-repository --repository-name $ECR_REPO --region $AWS_REGION

# Get repository URI
$AWS_ACCOUNT_ID = aws sts get-caller-identity --query Account --output text
$ECR_URI = "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO"
```

#### Step 2: Build and Push Docker Image

```powershell
# Login to ECR
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_URI

# Build image
docker build -t summonmind-validator:latest .

# Tag image
docker tag summonmind-validator:latest ${ECR_URI}:latest

# Push to ECR
docker push ${ECR_URI}:latest
```

#### Step 3: Deploy CloudFormation Stack

```powershell
# Deploy the stack
aws cloudformation deploy `
  --template-file cloudformation-ecs.yaml `
  --stack-name summonmind-validator-stack `
  --parameter-overrides ImageUri=${ECR_URI}:latest `
  --capabilities CAPABILITY_IAM `
  --region $AWS_REGION
```

#### Step 4: Get Application URL

```powershell
# Get Load Balancer URL
aws cloudformation describe-stacks `
  --stack-name summonmind-validator-stack `
  --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerURL'].OutputValue" `
  --output text
```

## Testing the Deployment

Once deployed, test your API:

```powershell
# Health check
curl http://your-load-balancer-url.amazonaws.com/

# Test validation endpoint
curl -X POST "http://your-load-balancer-url.amazonaws.com/validate" `
  -H "Content-Type: application/json" `
  -d '{\"schema\":{\"name\":\"string\"},\"data\":{\"name\":\"John\"},\"rules\":[]}'
```

## Architecture

The deployment creates:

- **VPC** with 2 public subnets across 2 availability zones
- **Application Load Balancer** for traffic distribution
- **ECS Fargate Cluster** with 2 running tasks
- **ECR Repository** for Docker images
- **CloudWatch Logs** for application logging
- **Security Groups** with port 8000 open

## Monitoring

### View Logs

```powershell
# View ECS service logs
aws logs tail /ecs/summonmind-validator --follow --region us-east-1
```

### Check Service Status

```powershell
# Check ECS service status
aws ecs describe-services `
  --cluster summonmind-validator-cluster `
  --services summonmind-validator-service `
  --region us-east-1
```

## Scaling

### Manual Scaling

```powershell
# Update desired task count
aws ecs update-service `
  --cluster summonmind-validator-cluster `
  --service summonmind-validator-service `
  --desired-count 4 `
  --region us-east-1
```

### Auto Scaling (Optional Enhancement)

Add Application Auto Scaling to CloudFormation template for automatic scaling based on CPU/memory usage.

## Cost Estimation

Approximate monthly costs (us-east-1):

- **ECS Fargate (2 tasks):** ~$30-40/month
  - CPU: 0.25 vCPU × 2 tasks
  - Memory: 0.5 GB × 2 tasks
- **Application Load Balancer:** ~$16-20/month
- **Data Transfer:** Variable based on usage
- **ECR Storage:** <$1/month

**Total:** ~$50-60/month for basic setup

## Updating the Application

### Update Code and Redeploy

```powershell
# 1. Make code changes to main.py

# 2. Build new image
docker build -t summonmind-validator:latest .

# 3. Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ECR_URI

# 4. Tag and push
docker tag summonmind-validator:latest ${ECR_URI}:latest
docker push ${ECR_URI}:latest

# 5. Force new deployment
aws ecs update-service `
  --cluster summonmind-validator-cluster `
  --service summonmind-validator-service `
  --force-new-deployment `
  --region us-east-1
```

## Cleanup / Delete Resources

To avoid ongoing charges:

```powershell
# Delete CloudFormation stack (removes all resources)
aws cloudformation delete-stack --stack-name summonmind-validator-stack --region us-east-1

# Wait for deletion to complete
aws cloudformation wait stack-delete-complete --stack-name summonmind-validator-stack --region us-east-1

# Delete ECR repository
aws ecr delete-repository --repository-name summonmind-validator --force --region us-east-1
```

## Alternative Deployment Options

### Option A: AWS Lambda (Serverless)

For lower traffic scenarios:
- Use **AWS Lambda** with API Gateway
- Use **Mangum** adapter for FastAPI
- Pay per request (more cost-effective for low traffic)

### Option B: Elastic Beanstalk

For simpler management:
- Use `Dockerrun.aws.json` (already created)
- Simpler deployment process
- Less control over infrastructure

### Option C: EC2 Instance

For maximum control:
- Deploy to EC2 instance
- Install Docker and run container
- Configure security groups manually

## Troubleshooting

### Issue: Tasks fail to start

**Check logs:**
```powershell
aws logs tail /ecs/summonmind-validator --follow --region us-east-1
```

### Issue: Cannot access Load Balancer URL

**Check security group:**
- Ensure port 8000 is open
- Ensure tasks are in "RUNNING" state

### Issue: Docker build fails

**Common causes:**
- Python dependencies incompatible with linux/amd64
- Missing files in context

**Solution:**
```powershell
docker build --platform linux/amd64 -t summonmind-validator:latest .
```

### Issue: ECR push fails

**Re-authenticate:**
```powershell
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ECR_URI
```

## Production Considerations

Before going to production:

1. **HTTPS/SSL:** Configure ACM certificate on ALB
2. **Custom Domain:** Add Route 53 DNS records
3. **Authentication:** Add API Gateway with Cognito/Lambda authorizer
4. **Rate Limiting:** Implement API throttling
5. **Monitoring:** Set up CloudWatch alarms
6. **Backup:** Enable automated backups if using databases
7. **Secrets:** Use AWS Secrets Manager for sensitive data
8. **WAF:** Add AWS WAF for security
9. **CI/CD:** Set up GitHub Actions / CodePipeline
10. **Auto Scaling:** Configure target tracking policies

## CI/CD Integration

### GitHub Actions Example

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to AWS ECS

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v1
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Login to ECR
        run: |
          aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_URI
      
      - name: Build and Push
        run: |
          docker build -t summonmind-validator:latest .
          docker tag summonmind-validator:latest $ECR_URI:latest
          docker push $ECR_URI:latest
      
      - name: Deploy to ECS
        run: |
          aws ecs update-service --cluster summonmind-validator-cluster \
            --service summonmind-validator-service --force-new-deployment
```

## Support

For issues or questions:
- Check AWS CloudFormation events
- Review ECS task logs in CloudWatch
- Verify IAM permissions
- Ensure Docker is running locally

## Summary

You now have a production-ready API deployed on AWS with:
- ✅ High availability (multi-AZ)
- ✅ Load balancing
- ✅ Auto-healing (ECS restarts failed tasks)
- ✅ Scalability (easily adjust task count)
- ✅ Monitoring (CloudWatch logs)
- ✅ Container orchestration (ECS Fargate)

**Next Steps:** Configure custom domain, HTTPS, and CI/CD pipeline.
