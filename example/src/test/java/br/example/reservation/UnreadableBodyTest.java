package br.example.reservation;

import java.io.IOException;
import java.util.stream.Stream;

import br.example.reservation.testsupport.RawHttp;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.params.provider.Arguments.argumentSet;

/** The connection fails while the body is read, so the server replaces the response of the application. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = "server.tomcat.connection-timeout=500ms")
@ExtendWith(OutputCaptureExtension.class)
class UnreadableBodyTest {

    private static final String HEADERS = "Content-Type: application/json\r\nIdempotency-Key: MARKER-KEY\r\n";
    private static final String PARTIAL_BODY = "{\"sku\":\"MARKER";

    @LocalServerPort
    private int port;

    static Stream<Arguments> unreadableBodies() {
        return Stream.of(
                argumentSet("corpo truncado", HEADERS + "Content-Length: 50\r\n\r\n" + PARTIAL_BODY, true),
                argumentSet("cliente parado no meio do corpo", HEADERS + "Content-Length: 50\r\n\r\n" + PARTIAL_BODY, false),
                argumentSet("bloco truncado", HEADERS + "Transfer-Encoding: chunked\r\n\r\n20\r\n" + PARTIAL_BODY, true),
                argumentSet("bloco inválido", HEADERS + "Transfer-Encoding: chunked\r\n\r\nMARKER\r\n\r\n", false),
                argumentSet("Accept de página", HEADERS + "Accept: text/html\r\nContent-Length: 50\r\n\r\n" + PARTIAL_BODY, true),
                argumentSet("Accept sem JSON", HEADERS + "Accept: text/plain\r\nContent-Length: 50\r\n\r\n" + PARTIAL_BODY, true));
    }

    @DisplayName("reserva-estoque/TC-06 — CA-04: corpo que a conexão não entrega é entrada inválida, em JSON")
    @ParameterizedTest
    @MethodSource("unreadableBodies")
    void unreadableBodyIsInvalidRequest(String headersAndBody, boolean finishSending) throws IOException {
        String response = RawHttp.post(port, headersAndBody, finishSending);

        assertThat(response).startsWith("HTTP/1.1 400 ").containsIgnoringCase("content-type: application/json");
        assertThat(response).contains("{\"code\":\"INVALID_REQUEST\"}").doesNotContain("timestamp");
    }

    @DisplayName("log-rejeicoes/TC-04 — CA-01, CA-02: corpo que a conexão não entrega gera uma linha, sem dados")
    @ParameterizedTest
    @MethodSource("unreadableBodies")
    void unreadableBodyIsLoggedOnce(String headersAndBody, boolean finishSending, CapturedOutput output) throws IOException {
        String response = RawHttp.post(port, headersAndBody, finishSending);

        assertThat(response).contains("{\"code\":\"INVALID_REQUEST\"}");
        assertThat(output.getAll().lines().filter(line -> line.contains(" WARN ") || line.contains(" ERROR ")))
                .singleElement().asString().endsWith("Reservation rejected: INVALID_REQUEST");
        assertThat(output.getAll()).doesNotContain("MARKER");
    }
}
