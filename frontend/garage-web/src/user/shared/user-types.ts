export interface User {
  id: string;
  email: string;
  displayName: string;
}

export type RegisterUserRequest = Omit<User, 'id'>;

export interface UserPreferences {
  emailNotifications: boolean;
  theme: 'system' | 'light' | 'dark';
}
