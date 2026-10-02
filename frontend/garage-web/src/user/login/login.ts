import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth/auth-service';
import { AuthError } from '../../core/auth/auth-types';

type Mode = 'sign-in' | 'sign-up';

const MIN_NEW_PASSWORD_LENGTH = 8;
const POST_LOGIN_ROUTE = '/projects';

@Component({
  selector: 'app-login-page',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.scss',
})
export class LoginPage {
  private readonly router = inject(Router);
  private readonly formBuilder = inject(FormBuilder);
  protected readonly auth = inject(AuthService);

  protected readonly mode = signal<Mode>('sign-in');
  protected readonly submitting = signal(false);
  protected readonly errorMessage = signal<string | null>(null);

  protected readonly loginForm = this.formBuilder.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });

  protected setMode(mode: Mode): void {
    if (this.submitting()) return;
    this.mode.set(mode);
    this.errorMessage.set(null);
  }

  protected async submit(): Promise<void> {
    if (this.submitting()) return;

    if (this.loginForm.invalid) {
      this.loginForm.markAllAsTouched();
      return;
    }

    const { email, password } = this.loginForm.getRawValue();
    if (this.mode() === 'sign-up' && password.length < MIN_NEW_PASSWORD_LENGTH) {
      this.errorMessage.set(`Use a password of at least ${MIN_NEW_PASSWORD_LENGTH} characters.`);
      return;
    }

    this.submitting.set(true);
    this.errorMessage.set(null);
    try {
      await (this.mode() === 'sign-up'
        ? this.auth.signUp(email, password)
        : this.auth.login(email, password));
      await this.router.navigateByUrl(POST_LOGIN_ROUTE);
    } catch (error) {
      this.errorMessage.set(error instanceof AuthError ? error.message : 'Something went wrong.');
      this.submitting.set(false);
    }
  }

  protected async signOut(): Promise<void> {
    await this.auth.logout();
  }
}
