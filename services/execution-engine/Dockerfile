FROM golang:1.22-alpine AS builder

WORKDIR /src
COPY go.mod ./
COPY . .
RUN go test ./...
RUN CGO_ENABLED=0 GOOS=linux go build -o /out/execution-engine .

FROM alpine:3.20
WORKDIR /app
COPY --from=builder /out/execution-engine /app/execution-engine
EXPOSE 8080
CMD ["/app/execution-engine"]

