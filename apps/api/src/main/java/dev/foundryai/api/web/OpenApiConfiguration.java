package dev.foundryai.api.web;

import io.swagger.v3.oas.annotations.OpenAPIDefinition;
import io.swagger.v3.oas.annotations.info.Info;

import org.springframework.context.annotation.Configuration;

@Configuration(proxyBeanMethods = false)
@OpenAPIDefinition(info = @Info(
		title = "Foundry AI API",
		version = "v1",
		description = "Versioned HTTP API for the Foundry AI platform."))
public class OpenApiConfiguration {
}
