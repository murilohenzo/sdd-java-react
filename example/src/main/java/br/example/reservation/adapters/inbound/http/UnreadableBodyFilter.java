package br.example.reservation.adapters.inbound.http;

import java.io.IOException;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.DispatcherType;
import jakarta.servlet.FilterChain;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * When the connection fails while the body is read, Tomcat discards the response of the application
 * and dispatches to its error page. This filter answers that dispatch with the rejection already decided.
 */
@Component
class UnreadableBodyFilter extends OncePerRequestFilter {

    private static final String REJECTION = UnreadableBodyFilter.class.getName() + ".REJECTION";

    private final ObjectMapper json;

    UnreadableBodyFilter(ObjectMapper json) {
        this.json = json;
    }

    static void remember(HttpServletRequest request, ReservationHttpErrors.ApiError rejection) {
        request.setAttribute(REJECTION, rejection);
    }

    @Override
    protected boolean shouldNotFilterErrorDispatch() {
        return false;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return request.getDispatcherType() != DispatcherType.ERROR || request.getAttribute(REJECTION) == null;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws IOException {
        response.setStatus(HttpStatus.BAD_REQUEST.value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        json.writeValue(response.getOutputStream(), request.getAttribute(REJECTION));
    }
}
