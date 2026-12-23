FROM node:20-alpine

# libc6-compat: necessário para Turbopack/SWC no Alpine
RUN apk add --no-cache libc6-compat

WORKDIR /app

# Copia manifests e instala deps na imagem (alimenta o named volume no 1º mount)
COPY package.json package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

EXPOSE 3000

# -H 0.0.0.0: escuta em todas as interfaces (senão o host não acessa)
CMD ["npm", "run", "dev", "--", "-H", "0.0.0.0"]