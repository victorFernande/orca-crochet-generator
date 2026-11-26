# Orca Crochet Studio 1.4.1

## Português

O SDK substituto saiu do plugin distribuído e permanece somente nos testes e
verificações offline. Dentro do OrcaSlicer, o plugin continua usando o SDK nativo.
Foram adicionadas verificações para impedir que o pacote recrie ou altere os
namespaces do host quando o SDK não está disponível.

O fluxo permanece igual: importar a bandeja ativa, escolher um objeto e a
superfície, calcular Preview e aplicar a cópia aprovada. Preservados os três
botões, dez idiomas, cores suportadas, cálculo em segundo plano e cancelamento.

## English

The distributed plugin no longer contains the substitute SDK. Offline tests and
build checks provide their own test-only substitute; OrcaSlicer continues to use
its native SDK. Added checks prevent distributions from recreating or changing
host namespaces when the SDK is unavailable.

The workflow is unchanged: import the active plate, choose one object and a
surface, calculate Preview and Apply the approved copy. Three buttons, ten offline
languages, supported colors, background calculation and cancellation are retained.

Verified with 89 plugin tests, 15 publisher tests, a build without installation,
and Chromium page/dock checks in ten languages using an isolated host substitute.
The open native project and installed plugin were not changed during verification.
