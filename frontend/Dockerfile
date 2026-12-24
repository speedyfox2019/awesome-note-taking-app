# Placeholder Dockerfile for the Plan B React frontend.
# Later implementation will:
# - receive VITE_API_BASE_URL as a build argument
# - build the Vite + React app
# - serve static files on container port 80
# - return index.html for client routes /, /login, and /admin
# This scaffold does not build a working React image.
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json .
# RUN npm install && npm run build

FROM nginx:1.27-alpine
# COPY nginx.conf /etc/nginx/conf.d/default.conf
# COPY --from=build /app/dist /usr/share/nginx/html
# EXPOSE 80
