import pandas as pd
import datetime
import os


class DataManager:
    def __init__(self):
        self.data_file = "data/production_data.csv"
        self.change_history = []
        self.load_data()

    def load_data(self):
        """Load data from CSV file"""
        try:
            if os.path.exists(self.data_file):
                self.data = pd.read_csv(self.data_file)
            else:
                # Create default empty dataframe with correct columns
                self.data = pd.DataFrame(
                    columns=[
                        "Nr",
                        "Sekcja",
                        "Mokre_netto",
                        "Suche_netto",
                        "Kolor",
                        "Pojemnik",
                    ]
                )

            # Ensure numeric columns are properly typed
            numeric_columns = ["Nr", "Mokre_netto", "Suche_netto"]
            for col in numeric_columns:
                if col in self.data.columns:
                    self.data[col] = pd.to_numeric(
                        self.data[col], errors="coerce"
                    ).fillna(0)

        except Exception as e:
            print(f"Error loading data: {e}")
            self.data = pd.DataFrame(
                columns=[
                    "Nr",
                    "Sekcja",
                    "Mokre_netto",
                    "Suche_netto",
                    "Kolor",
                    "Pojemnik",
                ]
            )

    def save_data(self):
        """Save data to CSV file"""
        try:
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            self.data.to_csv(self.data_file, index=False)
        except Exception as e:
            print(f"Error saving data: {e}")

    def get_data(self):
        """Get current data"""
        return self.data.copy()

    def add_record(self, record):
        """Add a new record"""
        new_record = pd.DataFrame([record])
        self.data = pd.concat([self.data, new_record], ignore_index=True)
        self.save_data()
        self.log_change("ADD", f"Added record with Nr: {record.get('Nr', 'N/A')}")
        return True

    def update_data(self, new_data):
        """Update entire dataset"""
        self.data = new_data.copy()
        self.save_data()
        self.log_change("UPDATE", "Data updated via editor")
        return True

    def delete_record(self, index):
        """Delete a record by index"""
        if 0 <= index < len(self.data):
            deleted_record = self.data.iloc[index]
            self.data = self.data.drop(index).reset_index(drop=True)
            self.save_data()
            self.log_change(
                "DELETE", f"Deleted record with Nr: {deleted_record.get('Nr', 'N/A')}"
            )
            return True
        return False

    def import_data(self, imported_df):
        """Import data from uploaded dataframe"""
        try:
            # Validate columns
            required_columns = [
                "Nr",
                "Sekcja",
                "Mokre_netto",
                "Suche_netto",
                "Kolor",
                "Pojemnik",
            ]
            if not all(col in imported_df.columns for col in required_columns):
                raise ValueError("Missing required columns")

            # Ensure numeric columns are properly typed
            numeric_columns = ["Nr", "Mokre_netto", "Suche_netto"]
            for col in numeric_columns:
                imported_df[col] = pd.to_numeric(
                    imported_df[col], errors="coerce"
                ).fillna(0)

            self.data = imported_df[required_columns].copy()
            self.save_data()
            self.log_change("IMPORT", f"Imported {len(imported_df)} records")
            return True
        except Exception as e:
            raise Exception(f"Import failed: {str(e)}")

    def filter_data(self, search_term="", section="", color="", container=""):
        """Filter data based on criteria"""
        filtered_data = self.data.copy()

        if search_term:
            mask = (
                filtered_data.astype(str)
                .apply(lambda x: x.str.contains(search_term, case=False, na=False))
                .any(axis=1)
            )
            filtered_data = filtered_data[mask]

        if section:
            filtered_data = filtered_data[filtered_data["Sekcja"] == section]

        if color:
            filtered_data = filtered_data[filtered_data["Kolor"] == color]

        if container:
            filtered_data = filtered_data[filtered_data["Pojemnik"] == container]

        return filtered_data

    def clear_data(self):
        """Clear all data"""
        self.data = pd.DataFrame(
            columns=["Nr", "Sekcja", "Mokre_netto", "Suche_netto", "Kolor", "Pojemnik"]
        )
        self.save_data()
        self.change_history = []
        self.log_change("CLEAR", "All data cleared")

    def log_change(self, action, details):
        """Log a change to history"""
        self.change_history.append(
            {
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "action": action,
                "details": details,
            }
        )
        # Keep only last 100 changes
        if len(self.change_history) > 100:
            self.change_history = self.change_history[-100:]

    def get_change_history(self):
        """Get change history"""
        return self.change_history.copy()
