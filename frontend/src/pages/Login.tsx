import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Card } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'
import { Lock, Mail } from 'lucide-react'

export default function LoginPage() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login({ email, password })
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-surface">
      <Card className="w-full max-w-md p-8">
        <div className="flex flex-col items-center justify-center mb-6">
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-10 w-auto mb-4"
          />
          <h1 className="text-xl font-semibold text-text">Log in</h1>
          <p className="text-sm text-text-muted">
            Enter your credentials to access DataPilot.
          </p>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-md border border-danger bg-danger-soft">
            <div className="flex items-start gap-2">
              <span className="w-4 h-4 flex-shrink-0 mt-0.5 text-danger">
                <span className="text-xs">!</span>
              </span>
              <p className="text-sm text-danger">{error}</p>
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Email"
            id="email"
            type="email"
            placeholder="name@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            icon={<Mail className="w-4 h-4" />}
          />
          <Input
            label="Password"
            id="password"
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={8}
            icon={<Lock className="w-4 h-4" />}
          />
          <Button
            type="submit"
            disabled={loading}
            className="w-full"
          >
            {loading ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>

        <p className="mt-6 text-xs text-text-muted text-center">
          Don't have an account?{' '}
          <Link to="/register" className="text-primary underline underline-offset-4 hover:text-primary-hover">
            Create an account
          </Link>
        </p>
      </Card>
    </div>
  )
}
