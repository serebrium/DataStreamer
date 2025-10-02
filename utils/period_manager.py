import psycopg2
import os
from datetime import datetime
import json
import pandas as pd

class PeriodManager:
    def __init__(self):
        self.db_url = os.environ.get('DATABASE_URL')
        if not self.db_url:
            print("Warning: DATABASE_URL environment variable is not set. Period management will be disabled.")
            self.db_url = None
    
    def get_connection(self):
        """Get database connection"""
        if not self.db_url:
            raise ValueError("Database not available")
        return psycopg2.connect(self.db_url)
    
    def close_period(self, period_name, start_date, end_date, current_data_df):
        """Close current period and archive data"""
        if not self.db_url:
            raise ValueError("Database not available")
            
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            
            # Calculate summary statistics
            total_records = len(current_data_df)
            total_wet = float(current_data_df['Mokre_netto'].sum()) if total_records > 0 else 0
            total_dry = float(current_data_df['Suche_netto'].sum()) if total_records > 0 else 0
            
            # Create metadata
            metadata = {
                'sections': current_data_df['Sekcja'].nunique() if total_records > 0 else 0,
                'colors': current_data_df['Kolor'].nunique() if total_records > 0 else 0,
                'containers': current_data_df['Pojemnik'].nunique() if total_records > 0 else 0
            }
            
            # Insert period record
            cursor.execute("""
                INSERT INTO periods (period_name, start_date, end_date, status, 
                                   total_records, total_wet, total_dry, metadata)
                VALUES (%s, %s, %s, 'closed', %s, %s, %s, %s)
                RETURNING id
            """, (period_name, start_date, end_date, total_records, total_wet, total_dry, json.dumps(metadata)))
            
            period_id = cursor.fetchone()[0]
            
            # Archive current data
            for _, row in current_data_df.iterrows():
                # Safely convert values with proper error handling
                nr = int(row['Nr']) if pd.notna(row['Nr']) else 0
                sekcja = str(row['Sekcja']) if pd.notna(row['Sekcja']) else ''
                mokre_netto = float(row['Mokre_netto']) if pd.notna(row['Mokre_netto']) else 0.0
                suche_netto = float(row['Suche_netto']) if pd.notna(row['Suche_netto']) else 0.0
                kolor = str(row['Kolor']) if pd.notna(row['Kolor']) else ''
                pojemnik = str(row['Pojemnik']) if pd.notna(row['Pojemnik']) else ''
                
                cursor.execute("""
                    INSERT INTO archived_production 
                    (period_id, nr, sekcja, mokre_netto, suche_netto, kolor, pojemnik)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (period_id, nr, sekcja, mokre_netto, suche_netto, kolor, pojemnik))
            
            conn.commit()
            cursor.close()
            
            return period_id
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"Error closing period: {str(e)}")
        finally:
            conn.close()
    
    def get_all_periods(self):
        """Get all archived periods"""
        if not self.db_url:
            return []
            
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, period_name, start_date, end_date, status,
                       total_records, total_wet, total_dry, metadata, closed_at
                FROM periods
                ORDER BY closed_at DESC
            """)
            
            periods = []
            for row in cursor.fetchall():
                periods.append({
                    'id': row[0],
                    'period_name': row[1],
                    'start_date': row[2],
                    'end_date': row[3],
                    'status': row[4],
                    'total_records': row[5],
                    'total_wet': float(row[6]) if row[6] else 0,
                    'total_dry': float(row[7]) if row[7] else 0,
                    'metadata': row[8],
                    'closed_at': row[9]
                })
            
            cursor.close()
            return periods
            
        except Exception as e:
            raise Exception(f"Error fetching periods: {str(e)}")
        finally:
            conn.close()
    
    def get_period_data(self, period_id):
        """Get archived data for a specific period"""
        if not self.db_url:
            return pd.DataFrame()
            
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT nr, sekcja, mokre_netto, suche_netto, kolor, pojemnik
                FROM archived_production
                WHERE period_id = %s
                ORDER BY nr
            """, (period_id,))
            
            import pandas as pd
            columns = ['Nr', 'Sekcja', 'Mokre_netto', 'Suche_netto', 'Kolor', 'Pojemnik']
            data = pd.DataFrame(cursor.fetchall(), columns=columns)
            
            cursor.close()
            return data
            
        except Exception as e:
            raise Exception(f"Error fetching period data: {str(e)}")
        finally:
            conn.close()
    
    def get_period_by_id(self, period_id):
        """Get period details by ID"""
        if not self.db_url:
            return None
            
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, period_name, start_date, end_date, status,
                       total_records, total_wet, total_dry, metadata, closed_at
                FROM periods
                WHERE id = %s
            """, (period_id,))
            
            row = cursor.fetchone()
            cursor.close()
            
            if row:
                return {
                    'id': row[0],
                    'period_name': row[1],
                    'start_date': row[2],
                    'end_date': row[3],
                    'status': row[4],
                    'total_records': row[5],
                    'total_wet': float(row[6]) if row[6] else 0,
                    'total_dry': float(row[7]) if row[7] else 0,
                    'metadata': row[8],
                    'closed_at': row[9]
                }
            return None
            
        except Exception as e:
            raise Exception(f"Error fetching period: {str(e)}")
        finally:
            conn.close()
    
    def delete_period(self, period_id):
        """Delete an archived period"""
        if not self.db_url:
            return False
            
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM periods WHERE id = %s", (period_id,))
            conn.commit()
            cursor.close()
            return True
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"Error deleting period: {str(e)}")
        finally:
            conn.close()
    
    def compare_periods(self, period_id_1, period_id_2):
        """Compare two periods"""
        if not self.db_url:
            raise ValueError("Database not available")
            
        period1 = self.get_period_by_id(period_id_1)
        period2 = self.get_period_by_id(period_id_2)
        
        if not period1 or not period2:
            raise Exception("One or both periods not found")
        
        comparison = {
            'period1': period1,
            'period2': period2,
            'differences': {
                'records_diff': period2['total_records'] - period1['total_records'],
                'wet_diff': period2['total_wet'] - period1['total_wet'],
                'dry_diff': period2['total_dry'] - period1['total_dry'],
                'records_pct': ((period2['total_records'] - period1['total_records']) / period1['total_records'] * 100) if period1['total_records'] > 0 else 0,
                'wet_pct': ((period2['total_wet'] - period1['total_wet']) / period1['total_wet'] * 100) if period1['total_wet'] > 0 else 0,
                'dry_pct': ((period2['total_dry'] - period1['total_dry']) / period1['total_dry'] * 100) if period1['total_dry'] > 0 else 0
            }
        }
        
        return comparison
