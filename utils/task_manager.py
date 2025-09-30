import datetime
import uuid

class TaskManager:
    def __init__(self):
        self.tasks = []
    
    def add_task(self, title, description="", priority="medium", deadline=None):
        """Add a new task"""
        task = {
            'id': str(uuid.uuid4()),
            'title': title,
            'description': description,
            'priority': priority,
            'status': 'new',
            'created_at': datetime.datetime.now().isoformat(),
            'deadline': deadline or datetime.date.today().isoformat(),
            'updated_at': datetime.datetime.now().isoformat()
        }
        self.tasks.append(task)
        return task['id']
    
    def get_tasks(self):
        """Get all tasks"""
        return self.tasks.copy()
    
    def get_task(self, task_id):
        """Get a specific task by ID"""
        for task in self.tasks:
            if task['id'] == task_id:
                return task.copy()
        return None
    
    def update_task_status(self, task_id, new_status):
        """Update task status"""
        for task in self.tasks:
            if task['id'] == task_id:
                task['status'] = new_status
                task['updated_at'] = datetime.datetime.now().isoformat()
                return True
        return False
    
    def update_task(self, task_id, **kwargs):
        """Update task fields"""
        for task in self.tasks:
            if task['id'] == task_id:
                for key, value in kwargs.items():
                    if key in task:
                        task[key] = value
                task['updated_at'] = datetime.datetime.now().isoformat()
                return True
        return False
    
    def delete_task(self, task_id):
        """Delete a task"""
        for i, task in enumerate(self.tasks):
            if task['id'] == task_id:
                del self.tasks[i]
                return True
        return False
    
    def get_tasks_by_status(self, status):
        """Get tasks filtered by status"""
        return [task for task in self.tasks if task['status'] == status]
    
    def get_overdue_tasks(self):
        """Get overdue tasks"""
        today = datetime.date.today().isoformat()
        overdue_tasks = []
        
        for task in self.tasks:
            if task['status'] != 'completed' and task['deadline'] < today:
                overdue_tasks.append(task)
        
        return overdue_tasks
    
    def get_upcoming_tasks(self, days=7):
        """Get tasks due within specified days"""
        future_date = (datetime.date.today() + datetime.timedelta(days=days)).isoformat()
        today = datetime.date.today().isoformat()
        
        upcoming_tasks = []
        for task in self.tasks:
            if (task['status'] != 'completed' and 
                today <= task['deadline'] <= future_date):
                upcoming_tasks.append(task)
        
        return upcoming_tasks
    
    def get_task_stats(self):
        """Get task statistics"""
        stats = {
            'total': len(self.tasks),
            'new': len([t for t in self.tasks if t['status'] == 'new']),
            'in_progress': len([t for t in self.tasks if t['status'] == 'in_progress']),
            'completed': len([t for t in self.tasks if t['status'] == 'completed']),
            'overdue': len(self.get_overdue_tasks())
        }
        return stats
    
    def clear_tasks(self):
        """Clear all tasks"""
        self.tasks = []
