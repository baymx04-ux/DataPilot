import * as React from 'react'
import * as TabsPrimitive from '@radix-ui/react-tabs'

export const Tabs = TabsPrimitive.Root
export const TabsList = TabsPrimitive.List
export const TabsTrigger = TabsPrimitive.Trigger
export const TabsContent = TabsPrimitive.Content

export interface TabsProps extends React.ComponentPropsWithoutRef<typeof TabsPrimitive.Root> {}
export interface TabsListProps extends React.ComponentPropsWithoutRef<typeof TabsPrimitive.List> {}
export interface TabsTriggerProps extends React.ComponentPropsWithoutRef<typeof TabsPrimitive.Trigger> {}
export interface TabsContentProps extends React.ComponentPropsWithoutRef<typeof TabsPrimitive.Content> {}
