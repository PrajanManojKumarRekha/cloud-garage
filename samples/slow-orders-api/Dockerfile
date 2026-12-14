FROM python:3.13-alpine
WORKDIR /shop
COPY shop/ .
# The data is built into the image, so each variant's schema change (for example an index) is part of its image.
RUN python seed.py && chmod -R a+rX /shop
EXPOSE 8000
CMD ["python", "app.py"]
