import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

class Analytics:
    def __init__(self):
        pass
    
    def get_section_analysis(self, data):
        """Analyze data by section"""
        if data.empty:
            return pd.DataFrame()
        
        section_stats = data.groupby('Sekcja').agg({
            'Mokre_netto': 'sum',
            'Suche_netto': 'sum'
        }).reset_index()
        
        return section_stats
    
    def get_color_analysis(self, data):
        """Analyze data by color"""
        if data.empty:
            return pd.DataFrame()
        
        # Filter out empty colors
        color_data = data[data['Kolor'].notna() & (data['Kolor'] != '')]
        
        if color_data.empty:
            return pd.DataFrame()
        
        color_stats = color_data['Kolor'].value_counts().reset_index()
        color_stats.columns = ['Kolor', 'count']
        
        return color_stats
    
    def get_container_analysis(self, data):
        """Analyze data by container"""
        if data.empty:
            return pd.DataFrame()
        
        # Filter out empty containers
        container_data = data[data['Pojemnik'].notna() & (data['Pojemnik'] != '')]
        
        if container_data.empty:
            return pd.DataFrame()
        
        container_stats = container_data['Pojemnik'].value_counts().reset_index()
        container_stats.columns = ['Pojemnik', 'count']
        
        return container_stats
    
    def get_weight_trends(self, data):
        """Analyze weight trends"""
        if data.empty:
            return pd.DataFrame()
        
        # Group by Nr (assuming it represents batch or time sequence)
        weight_trends = data.groupby('Nr').agg({
            'Mokre_netto': 'mean',
            'Suche_netto': 'mean'
        }).reset_index()
        
        return weight_trends
    
    def get_summary_stats(self, data):
        """Get summary statistics"""
        if data.empty:
            return {
                'total_records': 0,
                'total_wet_weight': 0,
                'total_dry_weight': 0,
                'unique_sections': 0,
                'unique_colors': 0,
                'unique_containers': 0
            }
        
        stats = {
            'total_records': len(data),
            'total_wet_weight': data['Mokre_netto'].sum(),
            'total_dry_weight': data['Suche_netto'].sum(),
            'unique_sections': data['Sekcja'].nunique(),
            'unique_colors': data[data['Kolor'].notna() & (data['Kolor'] != '')]['Kolor'].nunique(),
            'unique_containers': data[data['Pojemnik'].notna() & (data['Pojemnik'] != '')]['Pojemnik'].nunique()
        }
        
        return stats
    
    def calculate_efficiency(self, data):
        """Calculate efficiency metrics"""
        if data.empty:
            return pd.DataFrame()
        
        # Calculate dry/wet ratio as efficiency metric
        efficiency_data = data.copy()
        # Avoid division by zero
        efficiency_data['efficiency'] = efficiency_data.apply(
            lambda row: row['Suche_netto'] / row['Mokre_netto'] if row['Mokre_netto'] > 0 else 0, 
            axis=1
        )
        efficiency_data['efficiency'] = efficiency_data['efficiency'].fillna(0)
        
        # Group by section
        section_efficiency = efficiency_data.groupby('Sekcja').agg({
            'efficiency': 'mean',
            'Mokre_netto': 'sum',
            'Suche_netto': 'sum'
        }).reset_index()
        
        return section_efficiency
