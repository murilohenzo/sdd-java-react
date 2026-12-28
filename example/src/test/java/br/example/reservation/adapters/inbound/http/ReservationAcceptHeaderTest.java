package br.example.reservation.adapters.inbound.http;

import java.util.UUID;

import br.example.reservation.core.application.port.inbound.ReserveStock;
import br.example.reservation.core.domain.Reservation;
import br.example.reservation.core.domain.ReservationConfirmation;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(ReservationController.class)
class ReservationAcceptHeaderTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private ReserveStock reserveStock;

    @DisplayName("reserva-estoque/TC-05 — CA-01, CA-02: a confirmação chega em JSON mesmo com Accept que exclui JSON")
    @ParameterizedTest(name = "replay={0}, Accept: {2}")
    @CsvSource({"false, 201, text/plain", "true, 200, text/plain", "false, 201, application/xml"})
    void confirmationIgnoresTheAcceptHeader(boolean replay, int status, String accept) throws Exception {
        UUID id = UUID.randomUUID();
        given(reserveStock.reserve("request", "DEMO-1", 6))
                .willReturn(new ReservationConfirmation(new Reservation(id, "DEMO-1", 6), replay));

        reserve(accept, "{\"sku\":\"DEMO-1\",\"quantity\":6}")
                .andExpect(status().is(status))
                .andExpect(content().contentType(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.id").value(id.toString()));
    }

    @DisplayName("reserva-estoque/TC-05 — CA-04: a rejeição chega em JSON mesmo com Accept que exclui JSON")
    @ParameterizedTest
    @ValueSource(strings = {"text/plain", "text/html", "application/xml"})
    void rejectionIgnoresTheAcceptHeader(String accept) throws Exception {
        reserve(accept, "{\"sku\":\"DEMO-1\",\"quantity\":0}")
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.code").value("INVALID_REQUEST"));
    }

    private ResultActions reserve(String accept, String body) throws Exception {
        return mvc.perform(post("/reservations")
                .contentType(MediaType.APPLICATION_JSON)
                .header("Accept", accept)
                .header("Idempotency-Key", "request")
                .content(body));
    }
}
