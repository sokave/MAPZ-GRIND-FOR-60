FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -B -ntp dependency:go-offline
COPY coursework/models ./coursework/models
COPY src ./src
COPY web ./web
RUN mvn -B -ntp verify

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
RUN addgroup -S library && adduser -S library -G library
COPY --from=build /src/target/library-api.jar /app/library-api.jar
USER library
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=45s --retries=8 CMD wget -qO- http://127.0.0.1:8080/health || exit 1
ENTRYPOINT ["java","-jar","/app/library-api.jar"]
