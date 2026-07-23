# AWS Lambda container image for the multi-agent ticket resolver API.
# Built and pushed to ECR by .github/workflows/deploy.yml, deployed via
# template.yaml (AWS SAM).

FROM public.ecr.aws/lambda/python:3.12

COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

COPY src/ ${LAMBDA_TASK_ROOT}/src/
COPY main.py ${LAMBDA_TASK_ROOT}/

# Matches template.yaml's Handler: src.api.handler
CMD ["src.api.handler"]