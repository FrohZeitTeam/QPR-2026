"""Password-Policy.

V1: min 10 Zeichen (via Pydantic) + Block-Liste der Top-100 gängigen
Passwörter. Bei produktiver Schärfung kann hier eine HIBP-API-Anbindung
(k-anonymity) ergänzt werden.
"""

from __future__ import annotations

from fastapi import HTTPException, status


# Top-100 häufig benutzter Passwörter (gekürzt — Quelle: SecLists/seclists.org
# 10-million-password-list-top-100). Bewusst NICHT komplett, das Modul kann
# später ohne Schema-Migration erweitert werden.
COMMON_PASSWORDS: frozenset[str] = frozenset(
    line.strip().lower()
    for line in ["123456", "123456789", "qwerty", "password", "12345678", "111111", "123123", "1234567890", "1234567", "qwerty123", "000000", "1q2w3e", "abc123", "111111111", "1234", "1qaz2wsx", "dragon", "654321", "monkey", "123321", "letmein", "1q2w3e4r5t", "666666", "master", "mustang", "7777777", "superman", "michael", "football", "killer", "696969", "fuckyou", "121212", "654321", "baseball", "pokemon", "admin", "welcome", "1qaz2wsx", "login", "princess", "solo", "passw0rd", "starwars", "qwertyuiop", "iloveyou", "flower", "hello", "sunshine", "ashley", "123qwe", "trustno1", "batman", "thomas", "hottie", "loveme", "zaq12wsq", "freedom", "whatever", "access", "shadow", "harley", "jordan", "12345", "1234567", "azerty", "buster", "jennifer", "charlie", "andrew", "matthew", "tigger", "michelle", "joshua", "amanda", "summer", "george", "martin", "jackson", "hunter", "ranger", "chelsea", "diamond", "compaq", "jessica", "daniel", "michelle", "nicole", "anthony", "pepper", "asdfgh", "forever", "password1", "maverick", "rachel"]
)


def validate(password: str) -> None:
    if len(password) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwort muss mindestens 10 Zeichen lang sein",
        )
    if password.lower() in COMMON_PASSWORDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwort steht auf der Liste häufig benutzter Passwörter — bitte ein anderes wählen",
        )
