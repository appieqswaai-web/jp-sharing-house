@echo off
rem 更新網站：把 share_houses.csv 轉成 data.json，上傳到 S3，並清除 CloudFront 快取
cd /d "%~dp0"
set PROFILE=Peter
set REGION=ap-northeast-1
set STACK=share-house-site

py build_data.py || goto :err
aws cloudformation deploy --stack-name %STACK% --template-file template.yaml --profile %PROFILE% --region %REGION% || goto :err
for /f %%i in ('aws cloudformation describe-stacks --stack-name %STACK% --profile %PROFILE% --region %REGION% --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text') do set BUCKET=%%i
for /f %%i in ('aws cloudformation describe-stacks --stack-name %STACK% --profile %PROFILE% --region %REGION% --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text') do set DIST=%%i
aws s3 sync site s3://%BUCKET% --delete --profile %PROFILE% --region %REGION% || goto :err
aws cloudfront create-invalidation --distribution-id %DIST% --paths "/*" --profile %PROFILE% --query Invalidation.Id --output text
aws cloudformation describe-stacks --stack-name %STACK% --profile %PROFILE% --region %REGION% --query "Stacks[0].Outputs[?OutputKey=='WebsiteURL'].OutputValue" --output text
pause
exit /b 0
:err
echo 發生錯誤
pause
exit /b 1
