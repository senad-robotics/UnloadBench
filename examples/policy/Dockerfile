FROM docker.io/library/python:3.11-slim
WORKDIR /policy
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
RUN python -m pip install --no-cache-dir numpy==1.26.4
COPY unloadbench_policy/*.py ./unloadbench_policy/
COPY baselines/__init__.py baselines/depth_pick.py ./baselines/
COPY examples/policy/agent.py ./agent.py
USER 65534:65534
ENTRYPOINT ["python", "-u", "agent.py"]
