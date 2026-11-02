@echo off
rem 只做一次：建立 GitHub 自動部署用的 IAM 角色（github-sharehouse-deploy）
cd /d "%~dp0\.."
set PROFILE=Peter
set REGION=ap-northeast-1
for /f %%i in ('aws cloudformation describe-stacks --stack-name share-house-site --profile %PROFILE% --region %REGION% --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text') do set BUCKET=%%i
for /f %%i in ('aws cloudformation describe-stacks --stack-name share-house-site --profile %PROFILE% --region %REGION% --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text') do set DIST=%%i
echo bucket=%BUCKET% dist=%DIST%
aws cloudformation deploy --profile %PROFILE% --region %REGION% --stack-name share-house-github-deploy --template-file deploy/github-deploy-role.yaml --capabilities CAPABILITY_NAMED_IAM --parameter-overrides BucketName=%BUCKET% DistributionId=%DIST% || (echo 發生錯誤 & pause & exit /b 1)
echo 完成
pause
