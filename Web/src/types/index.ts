export interface Note {
  id: string;
  title: string;
  description: string;
  type: 'info' | 'success' | 'warning' | 'danger' | 'purple' | 'primary';
  icon: string;
  shared: boolean;
  shareCount?: number;
  date: string;
  isPinned?: boolean;
  isFavorite?: boolean;
  tasks?: Task[];
  images?: string[];
  link?: string;
}

export interface Task {
  id: string;
  text: string;
  completed: boolean;
}

export interface Tag {
  id: string;
  name: string;
  letter: string;
  color: 'success' | 'danger' | 'purple' | 'info' | 'warning';
}
