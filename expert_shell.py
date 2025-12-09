from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QLineEdit, QLabel, QTextEdit, QHBoxLayout, QListWidget,
    QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt
import sys
import json
import os

# --- Логика экспертной системы ---
class ExpertSystem:
    def __init__(self):
        self.facts = {}  # {"факт": cf}
        self.rules = []  # [{"if": [условия], "then": следствие, "cf": cf}]

    def add_fact(self, fact, cf):
        self.facts[fact] = cf

    def edit_fact(self, old_fact, new_fact, new_cf):
        if old_fact in self.facts:
            del self.facts[old_fact]
        self.facts[new_fact] = new_cf

    def delete_fact(self, fact):
        if fact in self.facts:
            del self.facts[fact]

    def add_rule(self, conditions, conclusion, cf):
        self.rules.append({"if": conditions, "then": conclusion, "cf": cf})

    def edit_rule(self, index, conditions, conclusion, cf):
        if 0 <= index < len(self.rules):
            self.rules[index] = {"if": conditions, "then": conclusion, "cf": cf}

    def delete_rule(self, index):
        if 0 <= index < len(self.rules):
            self.rules.pop(index)

    def infer(self):
        new_inferences = True
        inferred = {}
        while new_inferences:
            new_inferences = False
            for rule in self.rules:
                conditions = rule["if"]
                conclusion = rule["then"]
                rule_cf = rule["cf"]
                known_conditions = [self.facts.get(c) for c in conditions if c in self.facts]
                if len(known_conditions) == len(conditions):
                    result_cf = min(known_conditions) * rule_cf
                    if conclusion not in self.facts or result_cf > self.facts[conclusion]:
                        self.facts[conclusion] = result_cf
                        inferred[conclusion] = result_cf
                        new_inferences = True
        return inferred

    def save_to_file(self, filename):
        data = {"facts": self.facts, "rules": self.rules}
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def load_from_file(self, filename):
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.facts = data.get("facts", {})
            self.rules = data.get("rules", {})

# --- GUI ---
class ExpertSystemGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Экспертная система с редактируемой базой знаний")
        self.resize(950, 750)
        self.es = ExpertSystem()

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        # --- Факты ---
        self.fact_input = QLineEdit()
        self.fact_input.setPlaceholderText("Введите факт")
        self.cf_input = QLineEdit()
        self.cf_input.setPlaceholderText("Уверенность (0..1)")
        self.add_fact_button = QPushButton("Добавить/Изменить факт")
        self.add_fact_button.clicked.connect(self.add_or_edit_fact)
        self.delete_fact_button = QPushButton("Удалить выбранный факт")
        self.delete_fact_button.clicked.connect(self.delete_fact)
        fact_layout = QHBoxLayout()
        fact_layout.addWidget(self.fact_input)
        fact_layout.addWidget(self.cf_input)
        fact_layout.addWidget(self.add_fact_button)
        fact_layout.addWidget(self.delete_fact_button)
        self.layout.addLayout(fact_layout)

        self.fact_list = QListWidget()
        self.fact_list.itemClicked.connect(self.load_fact_into_inputs)
        self.layout.addWidget(QLabel("Факты:"))
        self.layout.addWidget(self.fact_list)

        # --- Правила ---
        self.conditions_input = QLineEdit()
        self.conditions_input.setPlaceholderText("Условия (через запятую)")
        self.conclusion_input = QLineEdit()
        self.conclusion_input.setPlaceholderText("Следствие")
        self.rule_cf_input = QLineEdit()
        self.rule_cf_input.setPlaceholderText("Уверенность правила (0..1)")
        self.add_rule_button = QPushButton("Добавить/Изменить правило")
        self.add_rule_button.clicked.connect(self.add_or_edit_rule)
        self.delete_rule_button = QPushButton("Удалить выбранное правило")
        self.delete_rule_button.clicked.connect(self.delete_rule)
        rule_layout = QHBoxLayout()
        rule_layout.addWidget(self.conditions_input)
        rule_layout.addWidget(self.conclusion_input)
        rule_layout.addWidget(self.rule_cf_input)
        rule_layout.addWidget(self.add_rule_button)
        rule_layout.addWidget(self.delete_rule_button)
        self.layout.addLayout(rule_layout)

        self.rule_list = QListWidget()
        self.rule_list.itemClicked.connect(self.load_rule_into_inputs)
        self.layout.addWidget(QLabel("Правила:"))
        self.layout.addWidget(self.rule_list)

        # --- Вывод ---
        self.infer_button = QPushButton("Построить вывод")
        self.infer_button.clicked.connect(self.show_inferences)
        self.layout.addWidget(self.infer_button)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.layout.addWidget(QLabel("Вывод:"))
        self.layout.addWidget(self.output_text)

        # --- Сохранение/Загрузка ---
        self.save_button = QPushButton("Сохранить базу знаний")
        self.save_button.clicked.connect(self.save_knowledge_dialog)
        self.load_button = QPushButton("Загрузить базу знаний")
        self.load_button.clicked.connect(self.load_knowledge_dialog)
        self.delete_file_button = QPushButton("Удалить выбранную базу знаний")
        self.delete_file_button.clicked.connect(self.delete_knowledge_file)
        save_load_layout = QHBoxLayout()
        save_load_layout.addWidget(self.save_button)
        save_load_layout.addWidget(self.load_button)
        save_load_layout.addWidget(self.delete_file_button)
        self.layout.addLayout(save_load_layout)

        # --- Пример базы ---
        self.load_example_knowledge()

    # --- Методы работы с фактами ---
    def add_or_edit_fact(self):
        fact = self.fact_input.text().strip()
        try:
            cf = float(self.cf_input.text())
        except:
            QMessageBox.warning(self, "Ошибка", "Уверенность должна быть числом 0..1")
            return
        if 0 <= cf <= 1 and fact:
            selected = self.fact_list.currentRow()
            if selected >= 0:
                old_fact = list(self.es.facts.keys())[selected]
                self.es.edit_fact(old_fact, fact, cf)
            else:
                self.es.add_fact(fact, cf)
            self.refresh_fact_list()
            self.fact_input.clear()
            self.cf_input.clear()

    def delete_fact(self):
        selected = self.fact_list.currentRow()
        if selected >= 0:
            fact = list(self.es.facts.keys())[selected]
            self.es.delete_fact(fact)
            self.refresh_fact_list()

    def load_fact_into_inputs(self):
        selected = self.fact_list.currentRow()
        if selected >= 0:
            fact = list(self.es.facts.keys())[selected]
            cf = self.es.facts[fact]
            self.fact_input.setText(fact)
            self.cf_input.setText(str(cf))

    def refresh_fact_list(self):
        self.fact_list.clear()
        for fact, cf in self.es.facts.items():
            self.fact_list.addItem(f"{fact} (CF={cf})")

    # --- Методы работы с правилами ---
    def add_or_edit_rule(self):
        conditions = [c.strip() for c in self.conditions_input.text().split(",") if c.strip()]
        conclusion = self.conclusion_input.text().strip()
        try:
            cf = float(self.rule_cf_input.text())
        except:
            QMessageBox.warning(self, "Ошибка", "Уверенность должна быть числом 0..1")
            return
        if conditions and conclusion and 0 <= cf <= 1:
            selected = self.rule_list.currentRow()
            if selected >= 0:
                self.es.edit_rule(selected, conditions, conclusion, cf)
            else:
                self.es.add_rule(conditions, conclusion, cf)
            self.refresh_rule_list()
            self.conditions_input.clear()
            self.conclusion_input.clear()
            self.rule_cf_input.clear()

    def delete_rule(self):
        selected = self.rule_list.currentRow()
        if selected >= 0:
            self.es.delete_rule(selected)
            self.refresh_rule_list()

    def load_rule_into_inputs(self):
        selected = self.rule_list.currentRow()
        if selected >= 0:
            rule = self.es.rules[selected]
            self.conditions_input.setText(", ".join(rule["if"]))
            self.conclusion_input.setText(rule["then"])
            self.rule_cf_input.setText(str(rule["cf"]))

    def refresh_rule_list(self):
        self.rule_list.clear()
        for r in self.es.rules:
            self.rule_list.addItem(f"ЕСЛИ {r['if']} ТО {r['then']} (CF={r['cf']})")

    # --- Вывод ---
    def show_inferences(self):
        inferred = self.es.infer()
        output = ""
        if inferred:
            for fact, cf in inferred.items():
                output += f"{fact} (уверенность {cf:.2f})\n"
        else:
            output += "Новые выводы отсутствуют.\n"
        self.output_text.setText(output)

    # --- Сохранение/загрузка базы через диалог ---
    def save_knowledge_dialog(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить базу знаний", "", "JSON Files (*.json)")
        if filename:
            if not filename.endswith(".json"):
                filename += ".json"
            self.es.save_to_file(filename)
            QMessageBox.information(self, "Сохранено", f"База знаний сохранена в {filename}")

    def load_knowledge_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Загрузить базу знаний", "", "JSON Files (*.json)")
        if filename:
            try:
                self.es.load_from_file(filename)
                self.refresh_fact_list()
                self.refresh_rule_list()
                QMessageBox.information(self, "Загружено", f"База знаний загружена из {filename}")
            except:
                QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить {filename}")

    def delete_knowledge_file(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Выберите базу знаний для удаления", "", "JSON Files (*.json)")
        if filename:
            try:
                os.remove(filename)
                QMessageBox.information(self, "Удалено", f"Файл {filename} удален")
            except:
                QMessageBox.warning(self, "Ошибка", f"Не удалось удалить {filename}")

    # --- Пример базы ---
    def load_example_knowledge(self):
        self.es.add_fact("Пациент жалуется на головную боль", 0.8)
        self.es.add_fact("Пациент жалуется на температуру", 0.7)
        self.es.add_rule(["Пациент жалуется на головную боль", "Пациент жалуется на температуру"], 
                         "Возможна простуда", 0.9)
        self.es.add_rule(["Возможна простуда"], "Рекомендовать отдых", 0.8)
        self.refresh_fact_list()
        self.refresh_rule_list()

# --- Запуск ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = ExpertSystemGUI()
    gui.show()
    sys.exit(app.exec())
