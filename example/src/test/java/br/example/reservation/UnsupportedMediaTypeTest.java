package br.example.reservation;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.List;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;

import static org.assertj.core.api.Assertions.assertThat;

// The explicit property gives this class its own context, so other HTTP tests do not consume its stock.
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = "reservation.initial-stock=10")
@ExtendWith(OutputCaptureExtension.class)
class UnsupportedMediaTypeTest {

    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String WHOLE_STOCK = "{\"sku\":\"DEMO-1\",\"quantity\":10}";

    // The JDK client is used because it does not add a Content-Type on its own.
    private final HttpClient client = HttpClient.newHttpClient();

    @LocalServerPort
    private int port;

    @ParameterizedTest(name = "{0}")
    @DisplayName("codigo-midia-nao-suportada/TC-01 — CA-01 a CA-03: tipo ausente ou não aceito responde 415 só com o código")
    @CsvSource(delimiter = '|', nullValues = "none", value = {
            "missing type                     | none                       | valid-key | {\"sku\":\"DEMO-1\",\"quantity\":10}",
            "missing type and key             | none                       | none      | {\"sku\":\"DEMO-1\",\"quantity\":10}",
            "missing type and broken body     | none                       | valid-key | {",
            "text                             | text/plain                 | valid-key | {\"sku\":\"DEMO-1\",\"quantity\":10}",
            "JSON derivative                  | application/vnd.stock+json | valid-key | {\"sku\":\"DEMO-1\",\"quantity\":10}",
            "malformed type                   | json                       | valid-key | {\"sku\":\"DEMO-1\",\"quantity\":10}"})
    void answersOnlyTheCode(String scenario, String type, String key, String body) throws Exception {
        HttpResponse<String> response = post("/reservations", type, key, body);

        assertUnsupportedMediaType(response);
        assertThat(response.headers().firstValue("Accept")).hasValue("application/json");
    }

    @ParameterizedTest
    @ValueSource(strings = {"text/plain", "text/html", "application/xml", "malformed"})
    @DisplayName("codigo-midia-nao-suportada/TC-05 — CA-01, CA-06: Accept que exclui JSON não muda a resposta nem o log")
    void ignoresTheAcceptHeader(String accept, CapturedOutput output) throws Exception {
        HttpRequest.Builder request = request("/reservations", "text/MARKER", "MARKER-KEY").header("Accept", accept);

        HttpResponse<String> response = send(request.POST(HttpRequest.BodyPublishers.ofString(WHOLE_STOCK)));

        assertUnsupportedMediaType(response);
        assertThat(response.headers().firstValue("Content-Type")).hasValue("application/json");
        assertOneWarningWithoutRequestData(output);
    }

    @Test
    @DisplayName("codigo-midia-nao-suportada/TC-02 — CA-04: a rejeição preserva o saldo e a chave")
    void keepsStockAndKeyAvailable() throws Exception {
        assertUnsupportedMediaType(post("/reservations", null, "whole-stock", WHOLE_STOCK));

        HttpResponse<String> resent = post("/reservations", "application/json", "whole-stock", WHOLE_STOCK);

        assertThat(resent.statusCode()).isEqualTo(201);
        assertThat(JSON.readTree(resent.body()).path("quantity").asInt()).isEqualTo(10);
    }

    @Test
    @DisplayName("codigo-midia-nao-suportada/TC-03 — CA-05: outros erros mantêm status e corpo")
    void leavesOtherErrorsUnchanged() throws Exception {
        HttpResponse<String> method = send(request("/reservations", null, null).GET());
        HttpResponse<String> route = post("/other", null, null, WHOLE_STOCK);
        HttpResponse<String> invalid = post("/reservations", "application/json", null, WHOLE_STOCK);

        assertThat(method.statusCode()).isEqualTo(405);
        assertThat(JSON.readTree(method.body()).has("code")).isFalse();
        assertThat(route.statusCode()).isEqualTo(404);
        assertThat(JSON.readTree(route.body()).has("code")).isFalse();
        assertThat(invalid.statusCode()).isEqualTo(400);
        assertThat(JSON.readTree(invalid.body())).isEqualTo(JSON.readTree("{\"code\":\"INVALID_REQUEST\"}"));
    }

    @ParameterizedTest(name = "{0}")
    @DisplayName("codigo-midia-nao-suportada/TC-04 — CA-06: a rejeição gera uma linha WARN sem dados da requisição")
    @CsvSource(nullValues = "none", value = {"missing type, none", "unknown type, text/MARKER", "malformed type, MARKER"})
    void logsTheCodeOnce(String scenario, String type, CapturedOutput output) throws Exception {
        assertUnsupportedMediaType(post("/reservations", type, "MARKER-KEY", "{\"sku\":\"MARKER-SKU\",\"quantity\":1}"));

        assertOneWarningWithoutRequestData(output);
    }

    private static void assertOneWarningWithoutRequestData(CapturedOutput output) {
        List<String> warnings = output.getAll().lines().filter(line -> line.contains(" WARN ")).toList();
        assertThat(warnings).singleElement().asString().contains("UNSUPPORTED_MEDIA_TYPE");
        // Spring lowercases the media type, so the comparison ignores the case.
        assertThat(output.getAll()).doesNotContainIgnoringCase("MARKER");
    }

    private static void assertUnsupportedMediaType(HttpResponse<String> response) throws IOException {
        JsonNode expected = JSON.readTree("{\"code\":\"UNSUPPORTED_MEDIA_TYPE\"}");
        assertThat(response.statusCode()).isEqualTo(415);
        assertThat(JSON.readTree(response.body())).isEqualTo(expected);
    }

    private HttpResponse<String> post(String path, String type, String key, String body) throws Exception {
        return send(request(path, type, key).POST(HttpRequest.BodyPublishers.ofString(body)));
    }

    private HttpRequest.Builder request(String path, String type, String key) {
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path));
        if (type != null) {
            request.header("Content-Type", type);
        }
        if (key != null) {
            request.header("Idempotency-Key", key);
        }
        return request;
    }

    private HttpResponse<String> send(HttpRequest.Builder request) throws Exception {
        return client.send(request.build(), HttpResponse.BodyHandlers.ofString());
    }
}
