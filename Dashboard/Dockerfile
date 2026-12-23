# Frontend image: builds the React app and serves it with nginx, which also
# forwards /api to the backend (BBOT_API_UPSTREAM).
#
# The backend is not containerised: it needs the private Chemputer packages
# and direct access to lab hardware, so it runs on the lab machine itself.

FROM node:20-alpine AS build
ENV CI=true
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
# Optional: point the build at a backend on another origin instead of /api.
ARG VITE_API_URL
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:stable-alpine
ENV BBOT_API_UPSTREAM=http://host.docker.internal:8000
COPY --from=build /app/dist /usr/share/nginx/html
COPY ./nginx/default.conf.template /etc/nginx/templates/default.conf.template
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
