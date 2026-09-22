import { computed, Injectable, signal } from '@angular/core';

import { RegisterUserAction } from './register-user.actions';
import {
  initialRegisterUserState,
  selectIsRegisteringUser,
  selectRegisteredUser,
  selectRegisterUserError,
} from './register-user.selectors';

@Injectable()
export class RegisterUserStore {
  private readonly state = signal(initialRegisterUserState);

  readonly error = computed(() => selectRegisterUserError(this.state()));
  readonly isRegistering = computed(() => selectIsRegisteringUser(this.state()));
  readonly registeredUser = computed(() => selectRegisteredUser(this.state()));

  dispatch(action: RegisterUserAction): void {
    switch (action.type) {
      case 'submitted':
        this.state.update((state) => ({
          ...state,
          error: null,
          status: 'loading',
        }));
        break;
      case 'succeeded':
        this.state.set({
          error: null,
          registeredUser: action.user,
          status: 'success',
        });
        break;
      case 'failed':
        this.state.update((state) => ({
          ...state,
          error: action.error,
          status: 'error',
        }));
        break;
      case 'reset':
        this.state.set(initialRegisterUserState);
        break;
    }
  }
}
