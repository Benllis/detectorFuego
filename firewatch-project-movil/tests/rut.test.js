import test from 'node:test';
import assert from 'node:assert/strict';
import { dvRut, rutValido, formatearRut, limpiarRut } from '../src/rut.js';

test('dígito verificador', () => {
  assert.equal(dvRut('12345678'), '5');
  assert.equal(dvRut('7654321'), '6');
  assert.equal(dvRut('11111111'), '1');
});
test('validación', () => {
  assert.ok(rutValido('12.345.678-5'));
  assert.ok(rutValido('123456785'));
  assert.ok(!rutValido('12.345.678-9'));
  assert.ok(!rutValido('1234'));
  assert.ok(!rutValido('abc'));
});
test('formato al escribir', () => {
  assert.equal(formatearRut('123456785'), '12.345.678-5');
  assert.equal(formatearRut('76543216'), '7.654.321-6');
  assert.equal(formatearRut('1'), '1');
  assert.equal(limpiarRut('12.345.678-k'), '12345678K');
});
