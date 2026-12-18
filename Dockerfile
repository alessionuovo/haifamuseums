FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py haifa.rq ./
COPY data data
COPY .streamlit .streamlit
ENV HOME=/tmp PORT=8080
USER 10001
EXPOSE 8080
CMD ["sh","-c","exec streamlit run app.py --server.headless=true --server.address=0.0.0.0 --server.port=$PORT"]
