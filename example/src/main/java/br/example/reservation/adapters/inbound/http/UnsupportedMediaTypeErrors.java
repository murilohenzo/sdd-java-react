package br.example.reservation.adapters.inbound.http;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Spring rejects the media type before choosing a controller, so an advice limited to
 * {@link ReservationController}, such as {@link ReservationHttpErrors}, never sees this error.
 */
@RestControllerAdvice
class UnsupportedMediaTypeErrors {

    @ExceptionHandler
    ResponseEntity<ReservationHttpErrors.ApiError> unsupportedMediaType(HttpMediaTypeNotSupportedException exception) {
        return ReservationHttpErrors.reject(HttpStatus.UNSUPPORTED_MEDIA_TYPE, exception.getHeaders(), "UNSUPPORTED_MEDIA_TYPE");
    }
}
