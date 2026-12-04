"""Small typed Classic-v6 condition surface, never raw SCUMM-C source input."""

from dataclasses import dataclass
import re


_SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")


@dataclass(frozen=True)
class NativePredicateSpec:
    builtin: str
    domain: str
    positive: str
    reference: str
    opcode: str


# An allow-list of reviewed native operands, not a declaration of full coverage.
NATIVE_PREDICATES = {
    "sound-active": NativePredicateSpec("isSoundRunning","sound","!=","0","0x98"),
    "actor-in-current-room": NativePredicateSpec("getActorRoom","actor","==","VAR_ROOM","0x8C"),
}


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool


def native_predicate_source(predicate: NativePredicate, scopes) -> str:
    """Resolve an authored target in its actual room and render one pure query."""
    spec = NATIVE_PREDICATES.get(predicate.kind)
    if spec is None or type(predicate.want) is not bool:
        raise ValueError("Keine unterstützte native Bedingung.")
    if not isinstance(predicate.subject,str) or not _SYMBOL.fullmatch(predicate.subject):
        raise ValueError("Ungültige Referenz der nativen Bedingung.")
    if predicate.subject not in scopes.get(spec.domain, ()):
        raise ValueError("Die native Bedingung verweist nicht auf eine Ressource dieses Raums.")
    comparison=spec.positive if predicate.want else ("==" if spec.positive=="!=" else "!=")
    return f"{spec.builtin}({predicate.subject}) {comparison} {spec.reference}"


def disjoint_native_predicates(first: NativePredicate, second: NativePredicate) -> bool:
    """Only opposite values of the same stable read prove no overlap."""
    return (
        first.kind in NATIVE_PREDICATES and first.kind == second.kind
        and isinstance(first.subject,str) and _SYMBOL.fullmatch(first.subject) is not None
        and first.subject == second.subject
        and type(first.want) is bool and type(second.want) is bool and first.want != second.want
    )
