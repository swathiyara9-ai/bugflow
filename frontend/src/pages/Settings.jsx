/*
 * Settings page for all logged-in roles (ADMIN, PROJECT_MANAGER, DEVELOPER, TESTER).
 * Contains two cards:
 *   1. Profile: shows User ID, Role, Email (all read-only), and editable Display Name.
 *      Calls PATCH /api/auth/me/.
 *   2. Change Password: current password, new password, confirm new password.
 *      Calls POST /api/auth/change-password/.
 * Reuses existing card, form-row, btn, and alert styles with apiErrorMessage.
 */

import React, { useEffect, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import api, { apiErrorMessage, saveTokens } from '../api/client'

export default function Settings() {
  const { user, updateUser } = useAuth()

  // Profile state
  const [displayName, setDisplayName] = useState(user?.display_name || '')
  const [profileLoading, setProfileLoading] = useState(false)
  const [profileSuccess, setProfileSuccess] = useState('')
  const [profileError, setProfileError] = useState('')

  // Password state
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [passwordLoading, setPasswordLoading] = useState(false)
  const [passwordSuccess, setPasswordSuccess] = useState('')
  const [passwordError, setPasswordError] = useState('')

  useEffect(() => {
    if (user?.display_name) {
      setDisplayName(user.display_name)
    }
  }, [user?.display_name])

  async function handleProfileSubmit(e) {
    e.preventDefault()
    setProfileError('')
    setProfileSuccess('')

    const trimmed = displayName.trim()
    if (!trimmed) {
      setProfileError('Display name is required.')
      return
    }

    setProfileLoading(true)
    try {
      const res = await api.patch('/auth/me/', { display_name: trimmed })
      updateUser(res.data)
      setProfileSuccess('Profile updated successfully.')
    } catch (err) {
      setProfileError(apiErrorMessage(err, 'Failed to update profile.'))
    } finally {
      setProfileLoading(false)
    }
  }

  async function handlePasswordSubmit(e) {
    e.preventDefault()
    setPasswordError('')
    setPasswordSuccess('')

    if (!currentPassword) {
      setPasswordError('Current password is required.')
      return
    }
    if (!newPassword) {
      setPasswordError('New password is required.')
      return
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('New password and confirmation do not match.')
      return
    }

    setPasswordLoading(true)
    try {
      const res = await api.post('/auth/change-password/', {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      })
      if (res.data.access && res.data.refresh) {
        const remember = localStorage.getItem('bugflow_remember') !== 'session'
        saveTokens(res.data.access, res.data.refresh, remember)
      }
      setPasswordSuccess('Password changed successfully.')
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (err) {
      setPasswordError(apiErrorMessage(err, 'Failed to change password.'))
    } finally {
      setPasswordLoading(false)
    }
  }

  return (
    <div className="page settings-page">
      <h1 className="page-title">Settings</h1>

      {/* Card 1: Profile */}
      <div className="card">
        <h3 className="card-title">Profile</h3>
        {profileSuccess && <div className="alert alert-success">{profileSuccess}</div>}
        {profileError && <div className="alert alert-error">{profileError}</div>}

        <form onSubmit={handleProfileSubmit} className="form">
          <div className="form-row two-up">
            <div>
              <label htmlFor="userId">User ID</label>
              <input
                id="userId"
                type="text"
                value={user?.user_id || ''}
                readOnly
                disabled
              />
            </div>
            <div>
              <label htmlFor="role">Role</label>
              <input
                id="role"
                type="text"
                value={user?.role || ''}
                readOnly
                disabled
              />
            </div>
          </div>

          <div className="form-row two-up">
            <div>
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="text"
                value={user?.email || ''}
                readOnly
                disabled
              />
            </div>
            <div>
              <label htmlFor="displayName">Display Name</label>
              <input
                id="displayName"
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                disabled={profileLoading}
                required
              />
            </div>
          </div>

          <div className="form-actions">
            <button
              type="submit"
              className="btn btn-primary"
              disabled={profileLoading}
            >
              {profileLoading ? 'Saving...' : 'Save Profile'}
            </button>
          </div>
        </form>
      </div>

      {/* Card 2: Change Password */}
      <div className="card">
        <h3 className="card-title">Change Password</h3>
        {passwordSuccess && <div className="alert alert-success">{passwordSuccess}</div>}
        {passwordError && <div className="alert alert-error">{passwordError}</div>}

        <form onSubmit={handlePasswordSubmit} className="form">
          <div className="form-row">
            <label htmlFor="currentPassword">Current Password</label>
            <input
              id="currentPassword"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              disabled={passwordLoading}
              required
              autoComplete="current-password"
            />
          </div>

          <div className="form-row two-up">
            <div>
              <label htmlFor="newPassword">New Password</label>
              <input
                id="newPassword"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                disabled={passwordLoading}
                required
                autoComplete="new-password"
              />
            </div>
            <div>
              <label htmlFor="confirmPassword">Confirm New Password</label>
              <input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={passwordLoading}
                required
                autoComplete="new-password"
              />
            </div>
          </div>

          <div className="form-actions">
            <button
              type="submit"
              className="btn btn-primary"
              disabled={passwordLoading}
            >
              {passwordLoading ? 'Updating Password...' : 'Change Password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
