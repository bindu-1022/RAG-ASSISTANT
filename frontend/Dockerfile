# Stage 1: Build React static bundle
FROM node:18-alpine AS build

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .
RUN npm run build

# Stage 2: Serve using Nginx
FROM nginx:alpine

# Copy built bundle to Nginx standard directory
COPY --from=build /app/dist /usr/share/nginx/html

# Overwrite standard Nginx configuration with our custom reverse proxy configs
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
