# Starter Dockerfile - deliberately inefficient. Your job in Task 2 is to fix it.
# Problems: full (~1 GB) base image, unpinned tag, runs as root, copies everything
# (tests, .git, local files) and invalidates the pip cache on every code change.
FROM public.ecr.aws/docker/library/python:3.12
COPY . /app
WORKDIR /app
RUN pip install -r requirements.txt
EXPOSE 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
