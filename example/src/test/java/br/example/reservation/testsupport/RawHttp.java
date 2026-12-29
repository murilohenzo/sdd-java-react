package br.example.reservation.testsupport;

import java.io.IOException;
import java.net.InetAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

/** Sends bytes that an HTTP client would refuse to produce. */
public final class RawHttp {

    private RawHttp() {
    }

    /** Posts to /reservations and reads until the server closes the connection. */
    public static String post(int port, String headersAndBody, boolean finishSending) throws IOException {
        String request = "POST /reservations HTTP/1.1\r\nHost: localhost\r\n" + headersAndBody;
        try (Socket socket = new Socket(InetAddress.getLoopbackAddress(), port)) {
            socket.setSoTimeout(5_000);
            socket.getOutputStream().write(request.getBytes(StandardCharsets.ISO_8859_1));
            if (finishSending) {
                socket.shutdownOutput();
            }
            return new String(socket.getInputStream().readAllBytes(), StandardCharsets.ISO_8859_1);
        }
    }
}
