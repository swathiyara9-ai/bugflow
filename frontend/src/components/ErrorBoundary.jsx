/*
 * ErrorBoundary wraps the whole routes tree (App.jsx).
 *
 * Why it exists (Phase 3.3 bug 1): in React 18 an error thrown while
 * rendering unmounts the entire tree, which shows a blank white page with
 * only a red message in the console. This component catches that error and
 * renders a friendly "Something went wrong" screen with a Back button
 * instead. It is a last-resort net; every page still handles its own
 * loading / error / empty states (rules.md section 8).
 */

import { Component } from 'react'

export default class ErrorBoundary extends Component {
  state = { error: null }

  // React calls this when a child throws during render.
  static getDerivedStateFromError(error) {
    return { error }
  }

  render() {
    if (this.state.error) {
      return (
        <div className="center-screen">
          <div className="success-card">
            <h1>Something went wrong</h1>
            <p className="muted">
              An unexpected error happened. Nothing was lost — go back and try again.
            </p>
            <button
              type="button"
              className="btn btn-primary btn-auto"
              onClick={() => window.history.back()}
            >
              Back
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}