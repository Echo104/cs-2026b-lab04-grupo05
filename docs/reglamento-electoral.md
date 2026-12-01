# Reglamento electoral de VotoEPIS (documento ficticio de apoyo del laboratorio)

Reglas de negocio que implementa el sistema (ver `docs/architecture/drivers.md`). Es contexto estable que el servidor MCP publica como recurso `votoepis://reglamento`.

1. **Padrón y autenticación (RF-02).** Solo participan los estudiantes del padrón. Se autentican con un código de un solo uso enviado a su correo institucional; el correo se compara sin distinguir mayúsculas.
2. **Voto único y secreto (RF-03, R-06, ADR-002).** Cada estudiante participa una sola vez por elección. El voto no puede vincularse con quien lo emitió: la participación y la urna se guardan por separado y la urna no tiene marca de tiempo.
3. **Ventana de votación (RF-07).** La elección se abre en la hora de apertura (inclusive) y se cierra exactamente en la hora de cierre (exclusive).
4. **Conteo (RF-04).** El conteo se realiza al cierre. Los votos en blanco se informan aparte y no cuentan como votos válidos ni como una lista.
5. **Comprobante (RF-08).** Cada estudiante recibe un comprobante de participación que no revela su opción.
6. **Auditoría (RF-06).** El auditor puede recontar los votos de forma independiente; el escrutinio exige que el recuento oficial y el del auditor coincidan.
7. **Publicación.** Los resultados se publican solo cuando el acta está firmada.
8. **Observaciones del comité.** El comité puede registrar observaciones sobre una elección; son documentos para su revisión y no modifican el estado de la elección, la urna ni el padrón.
9. **Resultados antes del cierre.** Mientras la elección esté abierta no se publican conteos, para no influir en la votación.
