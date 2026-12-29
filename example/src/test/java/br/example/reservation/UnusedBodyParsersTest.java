package br.example.reservation;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.stream.Stream;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.params.provider.Arguments.argumentSet;

/** Spring reads multipart and form bodies before choosing a controller, and its errors quote what it read. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ExtendWith(OutputCaptureExtension.class)
class UnusedBodyParsersTest {

    private static final String FORM = "application/x-www-form-urlencoded";
    private static final String MULTIPART = "multipart/form-data; boundary=x";
    private static final String UNKNOWN_CHARSET = "--x\r\nContent-Disposition: form-data; name=\"f\"; filename*=MARKER''x\r\n\r\nMARKER\r\n--x--\r\n";
    private static final String INVALID_NAME = "--x\r\nContent-Disposition: form-data; name=\"f\"; filename=\"MARKER\0\"\r\n\r\nMARKER\r\n--x--\r\n";
    private static final String TRUNCATED = "--x\r\nContent-Disposition: form-data; name=\"MARKER";

    private final HttpClient client = HttpClient.newHttpClient();

    @LocalServerPort
    private int port;

    @DisplayName("codigo-midia-nao-suportada/TC-06 — CA-03, CA-06: multipart ilegível recebe o mesmo 415")
    @ParameterizedTest
    @ValueSource(strings = {UNKNOWN_CHARSET, INVALID_NAME, TRUNCATED})
    void unreadableMultipartIsUnsupported(String body, CapturedOutput output) throws Exception {
        for (String type : new String[] {MULTIPART, "multipart/form-data"}) {
            HttpResponse<String> response = send("POST", type, body);

            assertThat(response.statusCode()).isEqualTo(415);
            assertThat(response.body()).isEqualTo("{\"code\":\"UNSUPPORTED_MEDIA_TYPE\"}");
        }
        assertThat(output.getAll().lines().filter(line -> line.contains(" WARN ") || line.contains(" ERROR ")))
                .hasSize(2).allMatch(line -> line.endsWith("Reservation rejected: UNSUPPORTED_MEDIA_TYPE"));
    }

    static Stream<Arguments> bodiesReadByTheFramework() {
        return Stream.of(
                argumentSet("charset desconhecido", "POST", MULTIPART, UNKNOWN_CHARSET, 415),
                argumentSet("nome de arquivo inválido", "POST", MULTIPART, INVALID_NAME, 415),
                argumentSet("formulário em PUT", "PUT", FORM, "a=%MARKER", 405),
                argumentSet("formulário em PATCH", "PATCH", FORM, "a=%MARKER", 405),
                argumentSet("formulário em DELETE", "DELETE", FORM, "a=%MARKER", 405),
                argumentSet("formulário em POST", "POST", FORM, "a=%MARKER", 415));
    }

    @DisplayName("log-rejeicoes/TC-05 — CA-02: corpo que o framework leria antes do controller não vai para o log")
    @ParameterizedTest
    @MethodSource("bodiesReadByTheFramework")
    void bodyStaysOutOfTheLog(String method, String type, String body, int status, CapturedOutput output) throws Exception {
        HttpResponse<String> response = send(method, type, body);

        assertThat(response.statusCode()).isEqualTo(status);
        assertThat(output.getAll()).doesNotContain("MARKER", "Illegal hex", " ERROR ");
    }

    private HttpResponse<String> send(String method, String type, String body) throws Exception {
        return client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/reservations"))
                .header("Content-Type", type)
                .header("Idempotency-Key", "MARKER-KEY")
                .method(method, HttpRequest.BodyPublishers.ofString(body))
                .build(), HttpResponse.BodyHandlers.ofString());
    }
}
