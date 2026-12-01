import * as React from 'react'

export interface PageContainerProps
  extends React.HTMLAttributes<HTMLDivElement> {
  title: string
  description?: string
}

export function PageContainer({
  title,
  description,
  children,
  className,
  ...props
}: PageContainerProps) {
  return (
    <div className={className} {...props}>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-text">{title}</h1>
        {description && (
          <p className="text-text-muted">{description}</p>
        )}
      </div>
      {children}
    </div>
  )
}
