FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --production
COPY . .
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s CMD wget -q -O- http://localhost:3000/health || exit 1
CMD ["node", "index.js"]
