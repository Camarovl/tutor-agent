# syntax=docker/dockerfile:1
FROM python:3.11-slim

# PYTHONUTF8：容器默认 locale 下打印中文 / emoji 不会因编码报错
ENV PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1 \
    LLM_TIMEOUT=120 \
    LLM_MAX_TOKENS=4000

WORKDIR /app

# 先拷依赖清单再安装，利用构建缓存加速重复构建
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 数据文件（chapters / question_bank / demo_wrong_questions）与数据库同放在 data/，
# 而 data/ 会被卷挂载覆盖。这里在镜像里留一份副本，启动时若卷是空的就补回去。
RUN mkdir -p /opt/seeddata /app/data /app/assets/uploads \
    && cp /app/data/*.json /opt/seeddata/

VOLUME ["/app/data"]
EXPOSE 8501

# Streamlit 自带健康检查端点，容器编排可据此判断服务是否就绪
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"

# 启动流程：
#   1. 挂载空卷时补齐 data/*.json（已存在则不覆盖）
#   2. 初始化数据库与演示数据（脚本幂等，已有知识点时跳过）
#   3. 启动 Streamlit
CMD ["sh", "-c", "mkdir -p /app/data && cp -n /opt/seeddata/*.json /app/data/ 2>/dev/null || true; python seed_data.py && exec streamlit run streamlit_app.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true --browser.gatherUsageStats=false"]
