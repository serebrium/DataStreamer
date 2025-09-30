import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import io
import datetime
from utils.data_manager import DataManager
from utils.analytics import Analytics
from utils.task_manager import TaskManager
from utils.translations import get_text, set_language, get_available_languages

# Page configuration
st.set_page_config(
    page_title="Smart Sheet - Производственные данные",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.data_manager = DataManager()
    st.session_state.analytics = Analytics()
    st.session_state.task_manager = TaskManager()
    st.session_state.language = 'ru'
    st.session_state.current_page = 'dashboard'

# Language selector in sidebar
with st.sidebar:
    st.title("🏭 Smart Sheet")
    
    # Language selection
    lang_options = get_available_languages()
    selected_lang = st.selectbox(
        "Язык / Język",
        options=list(lang_options.keys()),
        format_func=lambda x: lang_options[x],
        index=0 if st.session_state.language == 'ru' else 1
    )
    
    if selected_lang != st.session_state.language:
        st.session_state.language = selected_lang
        set_language(selected_lang)
        st.rerun()
    
    # Navigation
    st.markdown("---")
    
    pages = {
        'dashboard': get_text('nav_dashboard'),
        'analytics': get_text('nav_analytics'),
        'tasks': get_text('nav_tasks'),
        'settings': get_text('nav_settings')
    }
    
    for page_key, page_name in pages.items():
        if st.button(page_name, width="stretch", type="primary" if st.session_state.current_page == page_key else "secondary"):
            st.session_state.current_page = page_key
            st.rerun()

# Main content area
def render_dashboard():
    st.header(get_text('dashboard_title'))
    
    # Controls
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.subheader(get_text('production_data'))
    
    with col2:
        if st.button(get_text('add_record'), type="primary"):
            st.session_state.show_add_modal = True
    
    with col3:
        uploaded_file = st.file_uploader(get_text('import_csv'), type=['csv'], label_visibility="collapsed")
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file)
                st.session_state.data_manager.import_data(df)
                st.success(get_text('import_success'))
                st.rerun()
            except Exception as e:
                st.error(f"{get_text('import_error')}: {str(e)}")
    
    # Filters
    st.subheader(get_text('filters'))
    filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
    
    data = st.session_state.data_manager.get_data()
    
    with filter_col1:
        search_term = st.text_input(get_text('search'), placeholder=get_text('search_placeholder'))
    
    with filter_col2:
        sections = [''] + sorted(data['Sekcja'].dropna().unique().tolist())
        section_filter = st.selectbox(get_text('section'), sections)
    
    with filter_col3:
        colors = [''] + sorted(data['Kolor'].dropna().unique().tolist())
        color_filter = st.selectbox(get_text('color'), colors)
    
    with filter_col4:
        containers = [''] + sorted(data['Pojemnik'].dropna().unique().tolist())
        container_filter = st.selectbox(get_text('container'), containers)
    
    # Apply filters
    filtered_data = st.session_state.data_manager.filter_data(
        search_term=search_term,
        section=section_filter,
        color=color_filter,
        container=container_filter
    )
    
    # Data table with edit functionality
    if not filtered_data.empty:
        st.subheader(get_text('data_table'))
        
        # Display editable dataframe
        edited_df = st.data_editor(
            filtered_data,
            width="stretch",
            num_rows="dynamic",
            column_config={
                "Nr": st.column_config.NumberColumn(get_text('number'), min_value=1),
                "Sekcja": st.column_config.TextColumn(get_text('section')),
                "Mokre_netto": st.column_config.NumberColumn(get_text('wet_net'), min_value=0, format="%.1f"),
                "Suche_netto": st.column_config.NumberColumn(get_text('dry_net'), min_value=0, format="%.1f"),
                "Kolor": st.column_config.TextColumn(get_text('color')),
                "Pojemnik": st.column_config.TextColumn(get_text('container'))
            },
            key="data_editor"
        )
        
        # Update data if changes were made
        if not edited_df.equals(filtered_data):
            st.session_state.data_manager.update_data(edited_df)
            st.success(get_text('data_updated'))
            st.rerun()
        
        # Summary row
        st.markdown("---")
        total_wet = filtered_data['Mokre_netto'].sum()
        total_dry = filtered_data['Suche_netto'].sum()
        
        summary_col1, summary_col2, summary_col3 = st.columns(3)
        with summary_col1:
            st.metric(get_text('total_records'), len(filtered_data))
        with summary_col2:
            st.metric(get_text('total_wet'), f"{total_wet:.1f}")
        with summary_col3:
            st.metric(get_text('total_dry'), f"{total_dry:.1f}")
    
    else:
        st.info(get_text('no_data'))

def render_analytics():
    st.header(get_text('analytics_title'))
    
    data = st.session_state.data_manager.get_data()
    
    if data.empty:
        st.info(get_text('no_data_analytics'))
        return
    
    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(get_text('total_records'), len(data))
    
    with col2:
        total_wet = data['Mokre_netto'].sum()
        st.metric(get_text('total_wet_weight'), f"{total_wet:.1f}")
    
    with col3:
        total_dry = data['Suche_netto'].sum()
        st.metric(get_text('total_dry_weight'), f"{total_dry:.1f}")
    
    with col4:
        unique_sections = data['Sekcja'].nunique()
        st.metric(get_text('unique_sections'), unique_sections)
    
    # Charts
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader(get_text('weight_by_section'))
        section_data = st.session_state.analytics.get_section_analysis(data)
        if not section_data.empty:
            fig_section = px.bar(
                section_data,
                x='Sekcja',
                y=['Mokre_netto', 'Suche_netto'],
                title=get_text('weight_by_section'),
                labels={'value': get_text('weight'), 'variable': get_text('type')}
            )
            st.plotly_chart(fig_section, width="stretch")
    
    with chart_col2:
        st.subheader(get_text('color_distribution'))
        color_data = st.session_state.analytics.get_color_analysis(data)
        if not color_data.empty:
            fig_color = px.pie(
                color_data,
                values='count',
                names='Kolor',
                title=get_text('color_distribution')
            )
            st.plotly_chart(fig_color, width="stretch")
    
    # Container usage
    st.subheader(get_text('container_usage'))
    container_data = st.session_state.analytics.get_container_analysis(data)
    if not container_data.empty:
        fig_container = px.bar(
            container_data,
            x='Pojemnik',
            y='count',
            title=get_text('container_usage'),
            labels={'count': get_text('count'), 'Pojemnik': get_text('container')}
        )
        st.plotly_chart(fig_container, width="stretch")

def render_tasks():
    st.header(get_text('task_management'))
    
    # Task stats
    tasks = st.session_state.task_manager.get_tasks()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        new_count = len([t for t in tasks if t['status'] == 'new'])
        st.metric(get_text('new_tasks'), new_count)
    
    with col2:
        progress_count = len([t for t in tasks if t['status'] == 'in_progress'])
        st.metric(get_text('in_progress_tasks'), progress_count)
    
    with col3:
        completed_count = len([t for t in tasks if t['status'] == 'completed'])
        st.metric(get_text('completed_tasks'), completed_count)
    
    # Add new task
    with st.expander(get_text('add_task')):
        with st.form("add_task_form"):
            task_title = st.text_input(get_text('task_title'))
            task_description = st.text_area(get_text('task_description'))
            task_priority = st.selectbox(get_text('priority'), ['low', 'medium', 'high'])
            task_deadline = st.date_input(get_text('deadline'))
            
            if st.form_submit_button(get_text('add_task')):
                if task_title:
                    st.session_state.task_manager.add_task(
                        title=task_title,
                        description=task_description,
                        priority=task_priority,
                        deadline=task_deadline.isoformat()
                    )
                    st.success(get_text('task_added'))
                    st.rerun()
                else:
                    st.error(get_text('task_title_required'))
    
    # Display tasks
    if tasks:
        for task in tasks:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    status_color = {
                        'new': '🆕',
                        'in_progress': '⏳',
                        'completed': '✅'
                    }
                    st.write(f"{status_color.get(task['status'], '❓')} **{task['title']}**")
                    if task['description']:
                        st.write(task['description'])
                    st.write(f"📅 {task['deadline']} | 🔥 {task['priority'].title()}")
                
                with col2:
                    new_status = st.selectbox(
                        get_text('status'),
                        ['new', 'in_progress', 'completed'],
                        index=['new', 'in_progress', 'completed'].index(task['status']),
                        key=f"status_{task['id']}"
                    )
                    if new_status != task['status']:
                        st.session_state.task_manager.update_task_status(task['id'], new_status)
                        st.rerun()
                
                with col3:
                    if st.button(get_text('delete'), key=f"delete_{task['id']}", type="secondary"):
                        st.session_state.task_manager.delete_task(task['id'])
                        st.rerun()
                
                st.markdown("---")
    else:
        st.info(get_text('no_tasks'))

def render_settings():
    st.header(get_text('settings_title'))
    
    # PDF Report Generation
    st.subheader(get_text('pdf_report'))
    
    with st.expander(get_text('generate_pdf_report')):
        col1, col2 = st.columns(2)
        
        with col1:
            pdf_lang = st.selectbox(
                get_text('report_language'),
                options=['ru', 'pl'],
                format_func=lambda x: '🇷🇺 Русский' if x == 'ru' else '🇵🇱 Polski'
            )
            include_summary = st.checkbox(get_text('include_summary'), value=True)
            include_table = st.checkbox(get_text('include_table'), value=True)
        
        with col2:
            include_tasks = st.checkbox(get_text('include_tasks'), value=True)
            max_rows = st.number_input(get_text('max_table_rows'), min_value=10, max_value=100, value=50)
        
        if st.button(get_text('generate_pdf'), type="primary"):
            try:
                from utils.pdf_generator import PDFGenerator
                from utils.analytics import Analytics
                
                pdf_gen = PDFGenerator(language=pdf_lang)
                data = st.session_state.data_manager.get_data()
                
                # Get summary stats
                analytics = Analytics()
                summary_stats = {
                    'total_records': len(data),
                    'total_wet': data['Mokre_netto'].sum(),
                    'total_dry': data['Suche_netto'].sum(),
                    'unique_sections': data['Sekcja'].nunique()
                }
                
                # Get tasks if needed
                tasks = None
                if include_tasks:
                    tasks = st.session_state.task_manager.get_tasks()
                
                # Limit data rows
                limited_data = data.head(max_rows) if include_table else None
                
                # Generate PDF
                pdf_data = pdf_gen.generate_report(
                    data=limited_data,
                    summary_stats=summary_stats,
                    tasks=tasks,
                    include_summary=include_summary,
                    include_table=include_table,
                    include_tasks=include_tasks
                )
                
                # Download button
                st.download_button(
                    label=get_text('download_pdf'),
                    data=pdf_data,
                    file_name=f"production_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf"
                )
                st.success(get_text('pdf_generated'))
            except Exception as e:
                st.error(f"{get_text('pdf_error')}: {str(e)}")
    
    # Export section
    st.subheader(get_text('export_data'))
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button(get_text('export_csv'), type="primary"):
            data = st.session_state.data_manager.get_data()
            csv_buffer = io.StringIO()
            data.to_csv(csv_buffer, index=False)
            csv_data = csv_buffer.getvalue()
            
            st.download_button(
                label=get_text('download_csv'),
                data=csv_data,
                file_name=f"production_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    
    with col2:
        if st.button(get_text('export_json'), type="primary"):
            data = st.session_state.data_manager.get_data()
            json_data = data.to_json(orient='records', force_ascii=False, indent=2)
            
            st.download_button(
                label=get_text('download_json'),
                data=json_data,
                file_name=f"production_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
    
    # Data management
    st.subheader(get_text('data_management'))
    
    if st.button(get_text('clear_all_data'), type="secondary"):
        if st.checkbox(get_text('confirm_clear')):
            st.session_state.data_manager.clear_data()
            st.session_state.task_manager.clear_tasks()
            st.success(get_text('data_cleared'))
            st.rerun()
    
    # Change history
    st.subheader(get_text('change_history'))
    history = st.session_state.data_manager.get_change_history()
    
    if history:
        for entry in history[-10:]:  # Show last 10 changes
            st.write(f"**{entry['timestamp']}** - {entry['action']}: {entry['details']}")
    else:
        st.info(get_text('no_history'))

# Render current page
if st.session_state.current_page == 'dashboard':
    render_dashboard()
elif st.session_state.current_page == 'analytics':
    render_analytics()
elif st.session_state.current_page == 'tasks':
    render_tasks()
elif st.session_state.current_page == 'settings':
    render_settings()
