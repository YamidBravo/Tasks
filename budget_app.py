#!/usr/bin/env python3
"""Simple budget list manager with calculations."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import List

DATA_FILE = Path(__file__).with_name("budget_data.json")


@dataclass
class BudgetItem:
    name: str
    category: str
    amount: Decimal

    @staticmethod
    def from_dict(data: dict) -> "BudgetItem":
        return BudgetItem(
            name=data["name"],
            category=data.get("category", "General"),
            amount=Decimal(str(data["amount"])),
        )

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["amount"] = str(self.amount)
        return payload


@dataclass
class Budget:
    items: List[BudgetItem]
    limit: Decimal

    @staticmethod
    def load() -> "Budget":
        if not DATA_FILE.exists():
            return Budget(items=[], limit=Decimal("0"))
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        items = [BudgetItem.from_dict(item) for item in data.get("items", [])]
        limit = Decimal(str(data.get("limit", "0")))
        return Budget(items=items, limit=limit)

    def save(self) -> None:
        payload = {
            "items": [item.to_dict() for item in self.items],
            "limit": str(self.limit),
        }
        DATA_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def total(self) -> Decimal:
        return sum((item.amount for item in self.items), Decimal("0"))

    def remaining(self) -> Decimal:
        return self.limit - self.total()

    def totals_by_category(self) -> dict:
        totals: dict[str, Decimal] = {}
        for item in self.items:
            totals[item.category] = totals.get(item.category, Decimal("0")) + item.amount
        return totals


def format_currency(value: Decimal) -> str:
    return f"$ {value:.2f}"


def read_decimal(prompt: str) -> Decimal:
    while True:
        raw = input(prompt).strip().replace(",", ".")
        try:
            value = Decimal(raw)
        except InvalidOperation:
            print("Valor inválido. Ingresa un número válido.")
            continue
        return value


def prompt_item() -> BudgetItem:
    name = input("Nombre del gasto: ").strip()
    category = input("Categoría (opcional): ").strip() or "General"
    amount = read_decimal("Monto: ")
    return BudgetItem(name=name, category=category, amount=amount)


def list_items(budget: Budget) -> None:
    if not budget.items:
        print("No hay gastos registrados.")
        return
    print("\nLista de gastos:")
    for idx, item in enumerate(budget.items, start=1):
        print(
            f"{idx}. {item.name} | {item.category} | {format_currency(item.amount)}"
        )


def show_summary(budget: Budget) -> None:
    print("\nResumen del presupuesto:")
    print(f"Límite: {format_currency(budget.limit)}")
    print(f"Total gastado: {format_currency(budget.total())}")
    print(f"Restante: {format_currency(budget.remaining())}")
    print("\nTotales por categoría:")
    totals = budget.totals_by_category()
    if not totals:
        print("(sin categorías aún)")
        return
    for category, total in totals.items():
        print(f"- {category}: {format_currency(total)}")


def remove_item(budget: Budget) -> None:
    list_items(budget)
    if not budget.items:
        return
    index = read_decimal("Número del gasto a eliminar: ")
    if index % 1 != 0:
        print("Ingresa un número entero.")
        return
    idx = int(index)
    if idx < 1 or idx > len(budget.items):
        print("Número fuera de rango.")
        return
    removed = budget.items.pop(idx - 1)
    print(f"Se eliminó: {removed.name}")


def set_limit(budget: Budget) -> None:
    budget.limit = read_decimal("Nuevo límite de presupuesto: ")


def main() -> None:
    budget = Budget.load()

    actions = {
        "1": ("Agregar gasto", lambda: budget.items.append(prompt_item())),
        "2": ("Eliminar gasto", lambda: remove_item(budget)),
        "3": ("Ver lista de gastos", lambda: list_items(budget)),
        "4": ("Definir límite de presupuesto", lambda: set_limit(budget)),
        "5": ("Ver resumen y cálculos", lambda: show_summary(budget)),
        "6": ("Guardar y salir", None),
    }

    while True:
        print("\n=== Gestor de Presupuesto ===")
        for key, (label, _) in actions.items():
            print(f"{key}. {label}")
        choice = input("Elige una opción: ").strip()
        action = actions.get(choice)
        if not action:
            print("Opción inválida.")
            continue
        if choice == "6":
            budget.save()
            print("Datos guardados. ¡Hasta luego!")
            break
        _, callback = action
        if callback:
            callback()
            budget.save()


if __name__ == "__main__":
    main()
