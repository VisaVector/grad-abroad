import os

bind = "0.0.0.0:8000"
workers = int(os.environ.get("WEB_CONCURRENCY", "3"))  # NF4: سرور ۲ هسته‌ای
timeout = 30
graceful_timeout = 30
keepalive = 5
max_requests = 1000  # بازیافت workerها برای جلوگیری از رشد حافظه
max_requests_jitter = 100
worker_tmp_dir = "/dev/shm"
accesslog = "-"
errorlog = "-"
