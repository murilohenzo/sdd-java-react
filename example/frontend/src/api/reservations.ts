import { MAX_QUANTITY } from '../quantity';

export type Reservation = {
  id: string;
  sku: string;
  quantity: number;
};

export type ReservationRequest = {
  key: string;
  sku: string;
  quantity: number;
};

export type RejectionCode = 'INVALID_REQUEST' | 'SKU_NOT_FOUND' | 'KEY_REUSED' | 'INSUFFICIENT_STOCK';

/** A code only proves the rejection when it comes with the status the contract pairs it with. */
const REJECTION_CODES_BY_STATUS: Partial<Record<number, readonly RejectionCode[]>> = {
  400: ['INVALID_REQUEST'],
  404: ['SKU_NOT_FOUND'],
  409: ['KEY_REUSED', 'INSUFFICIENT_STOCK'],
};

export type ReservationAnswer =
  | { status: 'confirmed'; reservation: Reservation; alreadyExisted: boolean }
  | { status: 'rejected'; code: RejectionCode };

const TIMEOUT_IN_MS = 10_000;
const SKU_FORMAT = /^[A-Z0-9-]{1,40}$/;
const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function isReservation(value: unknown): value is Reservation {
  return (
    isRecord(value) &&
    typeof value.id === 'string' &&
    UUID.test(value.id) &&
    typeof value.sku === 'string' &&
    SKU_FORMAT.test(value.sku) &&
    typeof value.quantity === 'number' &&
    Number.isInteger(value.quantity) &&
    value.quantity > 0 &&
    value.quantity <= MAX_QUANTITY
  );
}

async function readBody(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch (cause: unknown) {
    throw new Error(`Resposta ilegível da API de reservas: HTTP ${response.status}`, { cause });
  }
}

/** Sends the reservation. Throws when the answer does not tell whether it was made. */
export async function postReservation({ key, sku, quantity }: ReservationRequest): Promise<ReservationAnswer> {
  const response = await fetch('/reservations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
    body: JSON.stringify({ sku, quantity }),
    signal: AbortSignal.timeout(TIMEOUT_IN_MS),
  });
  const body = await readBody(response);

  if ((response.status === 201 || response.status === 200) && isReservation(body)) {
    // The contract answers 200, not 201, when this key had already been confirmed.
    return { status: 'confirmed', reservation: body, alreadyExisted: response.status === 200 };
  }

  const code = isRecord(body)
    ? REJECTION_CODES_BY_STATUS[response.status]?.find((known) => known === body.code)
    : undefined;

  if (code === undefined) {
    throw new Error(`Resposta inesperada da API de reservas: HTTP ${response.status}`);
  }

  return { status: 'rejected', code };
}
