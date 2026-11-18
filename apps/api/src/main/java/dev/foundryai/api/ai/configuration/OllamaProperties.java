package dev.foundryai.api.ai.configuration;

import java.net.URI;
import java.time.Duration;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties(prefix = "foundry.ai.ollama")
public record OllamaProperties(
		@NotNull URI baseUrl,
		@NotBlank String model,
		@NotNull Duration connectTimeout,
		@NotNull Duration responseTimeout) {
}
