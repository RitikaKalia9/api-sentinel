# Gunicorn reads this file by itself when started from this folder.
workers = 2   # a second request is served while one check is running
timeout = 30  # seconds; a check stops after 10
