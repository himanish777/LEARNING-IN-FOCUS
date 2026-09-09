docker build -t food-system:1.0 .
docker images
docker run -d -p 7071:8080 --name food-container food-system:1.0
docker ps
docker logs food-container
docker login
docker tag food-system:1.0 himanish77/food-system:1.0
docker push himanish77/food-system:1.0
