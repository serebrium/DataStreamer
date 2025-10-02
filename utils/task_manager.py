import datetime
import uuid
from utils.db_manager import DatabaseManager

class TaskManager:
    def __init__(self):
        try:
            self.db = DatabaseManager()
        except Exception as e:
            print(f"Warning: Database not available: {e}")
            self.db = None
    
    def add_task(self, title, description="", priority="medium", deadline=None):
        """Add a new task"""
        if not self.db:
            return None
            
        task_id = str(uuid.uuid4())
        query = """
            INSERT INTO tasks (id, title, description, priority, status, deadline, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        now = datetime.datetime.now()
        deadline_date = deadline or datetime.date.today().isoformat()
        
        self.db.execute_query(query, (
            task_id, title, description, priority, 'new', 
            deadline_date, now, now
        ))
        return task_id
    
    def get_tasks(self):
        """Get all tasks"""
        if not self.db:
            return []
            
        query = "SELECT * FROM tasks ORDER BY created_at DESC"
        results = self.db.execute_query(query, fetch=True)
        
        # Convert to list of dicts with proper formatting
        tasks = []
        for row in results:
            task = dict(row)
            # Convert deadline to string if it's a date object
            if task.get('deadline'):
                task['deadline'] = str(task['deadline'])
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
            if task.get('updated_at'):
                task['updated_at'] = task['updated_at'].isoformat()
            tasks.append(task)
        
        return tasks
    
    def get_task(self, task_id):
        """Get a specific task by ID"""
        if not self.db:
            return None
            
        query = "SELECT * FROM tasks WHERE id = %s"
        results = self.db.execute_query(query, (task_id,), fetch=True)
        
        if results:
            task = dict(results[0])
            if task.get('deadline'):
                task['deadline'] = str(task['deadline'])
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
            if task.get('updated_at'):
                task['updated_at'] = task['updated_at'].isoformat()
            return task
        return None
    
    def update_task_status(self, task_id, new_status):
        """Update task status"""
        if not self.db:
            return False
            
        query = """
            UPDATE tasks 
            SET status = %s, updated_at = %s 
            WHERE id = %s
        """
        self.db.execute_query(query, (new_status, datetime.datetime.now(), task_id))
        return True
    
    def update_task(self, task_id, **kwargs):
        """Update task fields"""
        if not self.db or not kwargs:
            return False
        
        # Build dynamic update query
        set_clauses = []
        params = []
        
        for key, value in kwargs.items():
            if key not in ['id', 'created_at']:  # Don't update these fields
                set_clauses.append(f"{key} = %s")
                params.append(value)
        
        if not set_clauses:
            return False
        
        set_clauses.append("updated_at = %s")
        params.append(datetime.datetime.now())
        params.append(task_id)
        
        query = f"UPDATE tasks SET {', '.join(set_clauses)} WHERE id = %s"
        self.db.execute_query(query, tuple(params))
        return True
    
    def delete_task(self, task_id):
        """Delete a task"""
        if not self.db:
            return False
            
        query = "DELETE FROM tasks WHERE id = %s"
        self.db.execute_query(query, (task_id,))
        return True
    
    def get_tasks_by_status(self, status):
        """Get tasks filtered by status"""
        if not self.db:
            return []
            
        query = "SELECT * FROM tasks WHERE status = %s ORDER BY created_at DESC"
        results = self.db.execute_query(query, (status,), fetch=True)
        
        tasks = []
        for row in results:
            task = dict(row)
            if task.get('deadline'):
                task['deadline'] = str(task['deadline'])
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
            if task.get('updated_at'):
                task['updated_at'] = task['updated_at'].isoformat()
            tasks.append(task)
        
        return tasks
    
    def get_overdue_tasks(self):
        """Get overdue tasks"""
        if not self.db:
            return []
            
        query = """
            SELECT * FROM tasks 
            WHERE status != 'completed' 
            AND deadline < CURRENT_DATE
            ORDER BY deadline ASC
        """
        results = self.db.execute_query(query, fetch=True)
        
        tasks = []
        for row in results:
            task = dict(row)
            if task.get('deadline'):
                task['deadline'] = str(task['deadline'])
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
            if task.get('updated_at'):
                task['updated_at'] = task['updated_at'].isoformat()
            tasks.append(task)
        
        return tasks
    
    def get_upcoming_tasks(self, days=7):
        """Get tasks due within specified days"""
        if not self.db:
            return []
            
        query = """
            SELECT * FROM tasks 
            WHERE status != 'completed' 
            AND deadline >= CURRENT_DATE
            AND deadline <= CURRENT_DATE + (%s * INTERVAL '1 day')
            ORDER BY deadline ASC
        """
        results = self.db.execute_query(query, (days,), fetch=True)
        
        tasks = []
        for row in results:
            task = dict(row)
            if task.get('deadline'):
                task['deadline'] = str(task['deadline'])
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
            if task.get('updated_at'):
                task['updated_at'] = task['updated_at'].isoformat()
            tasks.append(task)
        
        return tasks
    
    def get_task_stats(self):
        """Get task statistics"""
        if not self.db:
            return {
                'total': 0,
                'new': 0,
                'in_progress': 0,
                'completed': 0,
                'overdue': 0
            }
            
        query = """
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'new') as new,
                COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress,
                COUNT(*) FILTER (WHERE status = 'completed') as completed,
                COUNT(*) FILTER (WHERE status != 'completed' AND deadline < CURRENT_DATE) as overdue
            FROM tasks
        """
        results = self.db.execute_query(query, fetch=True)
        
        if results:
            return dict(results[0])
        
        return {
            'total': 0,
            'new': 0,
            'in_progress': 0,
            'completed': 0,
            'overdue': 0
        }
    
    def clear_tasks(self):
        """Clear all tasks"""
        if not self.db:
            return False
            
        query = "DELETE FROM tasks"
        self.db.execute_query(query)
        return True
