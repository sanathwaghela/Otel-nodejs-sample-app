FROM node:18-alpine

WORKDIR /app

COPY package.json .
RUN apk add --no-cache curl
RUN npm install 

COPY index.js .

EXPOSE 3000

CMD ["node", "index.js"]
