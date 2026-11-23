FROM node:22-alpine

ENV NODE_ENV=development
ENV NEXT_TELEMETRY_DISABLED=1

RUN corepack enable

WORKDIR /workspace

# Copy the monorepo and install dependencies.
COPY . .

WORKDIR /workspace/apps/web

RUN pnpm install --frozen-lockfile

EXPOSE 3000

CMD ["pnpm", "dev", "--hostname", "0.0.0.0"]