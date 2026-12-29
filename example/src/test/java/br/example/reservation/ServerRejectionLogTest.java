package br.example.reservation;

import java.io.IOException;

import br.example.reservation.testsupport.RawHttp;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.annotation.DirtiesContext;

import static org.assertj.core.api.Assertions.assertThat;

// Tomcat logs only the first malformed request of each processor, so every case needs a new server.
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_EACH_TEST_METHOD)
@ExtendWith(OutputCaptureExtension.class)
class ServerRejectionLogTest {

    @LocalServerPort
    private int port;

    @DisplayName("log-rejeicoes/TC-03 — CA-02: recusa do servidor antes da aplicação não expõe chave nem corpo")
    @ParameterizedTest
    @ValueSource(strings = {
            "Idempotency-Key: MARKER\u0001KEY\r\nContent-Length: 0\r\n\r\n",
            "Idempotency-Key MARKER\r\nContent-Length: 0\r\n\r\n",
            // The body is longer than declared, so the server reads the rest as another request.
            "Idempotency-Key: request\r\nContent-Length: 30\r\n\r\n{\"sku\":\"OTHER-1\",\"quantity\":1}{\"sku\":\"MARKER\"}\r\n\r\n"})
    void malformedRequestStaysOutOfTheLog(String headersAndBody, CapturedOutput output) throws IOException {
        String response = RawHttp.post(port, "Content-Type: application/json\r\n" + headersAndBody, false);

        assertThat(response).contains("HTTP/1.1 400").contains("text/html");
        assertThat(output.getAll()).doesNotContain("MARKER");
    }
}
