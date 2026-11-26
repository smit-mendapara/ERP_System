import React, { useState } from 'react'
import { Link } from 'react-router-dom'

import AppSelect from '@/components/ui/AppSelect'
export default function SettingsAndRulesTab({
  rules = [],
  settings = {},
  librarians = [],
  onUpdateRule,
  onUpdateSettings,
}) {
  const [editingRule, setEditingRule] = useState(null)
  const [ruleFormData, setRuleFormData] = useState({})

  const handleOpenEditRule = (rule) => {
    setEditingRule(rule)
    setRuleFormData({
      borrowing_period_days: rule.borrowing_period_days,
      max_active_books: rule.max_active_books,
      max_renewals: rule.max_renewals,
      renewal_duration_days: rule.renewal_duration_days,
      reservation_eligibility: rule.reservation_eligibility,
      fine_enabled: rule.fine_enabled,
      fine_rate_per_day: rule.fine_rate_per_day,
      grace_period_days: rule.grace_period_days,
      max_fine_amount: rule.max_fine_amount,
    })
  }

  const handleSaveRule = async (e) => {
    e.preventDefault()
    if (!editingRule) return
    await onUpdateRule(editingRule.borrower_type, ruleFormData)
    setEditingRule(null)
  }

  const designatedLibrarians = librarians.filter((u) => u.is_librarian)

  return (
    <div className="space-y-8">
      {/* 1. Borrowing Rules Configuration */}
      <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
        <div className="flex justify-between items-center">
          <div>
            <h3 className="text-base font-bold text-foreground">Borrowing & Circulation Rules</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Configurable borrowing periods, book limits, renewals, and fine policies separately by borrower category.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border">
              <tr>
                <th className="py-3 px-4">Borrower Category</th>
                <th className="py-3 px-4">Borrowing Period</th>
                <th className="py-3 px-4">Max Active Books</th>
                <th className="py-3 px-4">Max Renewals</th>
                <th className="py-3 px-4">Renewal Duration</th>
                <th className="py-3 px-4">Fines Enabled</th>
                <th className="py-3 px-4">Daily Fine Rate</th>
                <th className="py-3 px-4">Grace Period</th>
                <th className="py-3 px-4">Max Fine Cap</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-foreground">
              {rules.map((rule) => (
                <tr key={rule.borrower_type} className="hover:bg-muted/50">
                  <td className="py-3 px-4 font-bold text-primary">{rule.borrower_type_display}</td>
                  <td className="py-3 px-4 font-medium">{rule.borrowing_period_days} days</td>
                  <td className="py-3 px-4 font-mono">{rule.max_active_books} books</td>
                  <td className="py-3 px-4 font-mono">{rule.max_renewals}</td>
                  <td className="py-3 px-4 font-medium">{rule.renewal_duration_days} days</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-0.5 rounded-full text-3xs font-bold ${rule.fine_enabled ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
                      }`}>
                      {rule.fine_enabled ? 'Yes' : 'No'}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono">₹{rule.fine_rate_per_day}</td>
                  <td className="py-3 px-4 font-mono">{rule.grace_period_days} days</td>
                  <td className="py-3 px-4 font-mono">₹{rule.max_fine_amount}</td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => handleOpenEditRule(rule)}
                      className="px-2.5 py-1 bg-muted/50 hover:bg-primary/10 hover:text-primary border border-border rounded-lg text-2xs font-semibold transition"
                    >
                      Edit Rule
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Rule Modal */}
      {editingRule && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-background rounded-xl max-w-lg w-full p-6 shadow-xl border border-border space-y-4">
            <h3 className="text-base font-bold text-foreground">
              Edit Borrowing Rule: {editingRule.borrower_type_display}
            </h3>

            <form onSubmit={handleSaveRule} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-2xs font-bold text-foreground uppercase mb-1">Borrowing Period (Days)</label>
                  <input
                    type="number"
                    min="1"
                    value={ruleFormData.borrowing_period_days}
                    onChange={(e) => setRuleFormData({ ...ruleFormData, borrowing_period_days: e.target.value })}
                    className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                    required
                  />
                </div>
                <div>
                  <label className="block text-2xs font-bold text-foreground uppercase mb-1">Max Active Books</label>
                  <input
                    type="number"
                    min="1"
                    value={ruleFormData.max_active_books}
                    onChange={(e) => setRuleFormData({ ...ruleFormData, max_active_books: e.target.value })}
                    className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-2xs font-bold text-foreground uppercase mb-1">Max Renewals</label>
                  <input
                    type="number"
                    min="0"
                    value={ruleFormData.max_renewals}
                    onChange={(e) => setRuleFormData({ ...ruleFormData, max_renewals: e.target.value })}
                    className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                    required
                  />
                </div>
                <div>
                  <label className="block text-2xs font-bold text-foreground uppercase mb-1">Renewal Extension (Days)</label>
                  <input
                    type="number"
                    min="1"
                    value={ruleFormData.renewal_duration_days}
                    onChange={(e) => setRuleFormData({ ...ruleFormData, renewal_duration_days: e.target.value })}
                    className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                    required
                  />
                </div>
              </div>

              <div className="border-t border-border pt-3 space-y-3">
                <label className="flex items-center space-x-2 text-xs text-foreground font-semibold cursor-pointer">
                  <input
                    type="checkbox"
                    checked={ruleFormData.fine_enabled}
                    onChange={(e) => setRuleFormData({ ...ruleFormData, fine_enabled: e.target.checked })}
                    className="rounded-sm text-primary h-4 w-4"
                  />
                  <span>Enable Overdue Fines for {editingRule.borrower_type_display}</span>
                </label>

                {ruleFormData.fine_enabled && (
                  <div className="grid grid-cols-3 gap-2">
                    <div>
                      <label className="block text-3xs font-bold text-muted-foreground uppercase mb-1">Fine/Day (₹)</label>
                      <input
                        type="number"
                        step="0.5"
                        min="0"
                        value={ruleFormData.fine_rate_per_day}
                        onChange={(e) => setRuleFormData({ ...ruleFormData, fine_rate_per_day: e.target.value })}
                        className="w-full px-2.5 py-1.5 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-3xs font-bold text-muted-foreground uppercase mb-1">Grace Period (Days)</label>
                      <input
                        type="number"
                        min="0"
                        value={ruleFormData.grace_period_days}
                        onChange={(e) => setRuleFormData({ ...ruleFormData, grace_period_days: e.target.value })}
                        className="w-full px-2.5 py-1.5 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-3xs font-bold text-muted-foreground uppercase mb-1">Max Fine (₹)</label>
                      <input
                        type="number"
                        step="1"
                        min="0"
                        value={ruleFormData.max_fine_amount}
                        onChange={(e) => setRuleFormData({ ...ruleFormData, max_fine_amount: e.target.value })}
                        className="w-full px-2.5 py-1.5 bg-muted/50 border border-border rounded-xl text-xs font-mono"
                      />
                    </div>
                  </div>
                )}
              </div>

              <div className="flex justify-end space-x-2 pt-3">
                <button
                  type="button"
                  onClick={() => setEditingRule(null)}
                  className="px-4 py-2 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold shadow-xs"
                >
                  Save Policy Rule
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 2. Global Library Settings */}
      <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
        <h3 className="text-base font-bold text-foreground">Global Library Configuration</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 bg-muted/50 rounded-xl border border-border/60 flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-foreground">Reservation Collection Period</p>
              <p className="text-2xs text-muted-foreground">Days held for pickup after notification before reservation expires.</p>
            </div>
            <AppSelect
              value={settings.default_collection_period_days || 2}
              onChange={(e) => onUpdateSettings({ default_collection_period_days: parseInt(e.target.value) })}
              className="px-3 py-1.5 bg-background border border-border rounded-xl text-xs font-bold font-mono"
            >
              <option value="1">1 Day</option>
              <option value="2">2 Days (Default)</option>
              <option value="3">3 Days</option>
              <option value="5">5 Days</option>
            </AppSelect>
          </div>

          <div className="p-4 bg-muted/50 rounded-xl border border-border/60 flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-foreground">Borrower Portal Self-Renewal</p>
              <p className="text-2xs text-muted-foreground">Allow students & staff to renew eligible books from their portal.</p>
            </div>
            <input
              type="checkbox"
              checked={settings.allow_borrower_self_renew ?? true}
              onChange={(e) => onUpdateSettings({ allow_borrower_self_renew: e.target.checked })}
              className="rounded-sm text-primary h-5 w-5"
            />
          </div>

          <div className="p-4 bg-muted/50 rounded-xl border border-border/60 flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-foreground">Borrower Portal Reservations</p>
              <p className="text-2xs text-muted-foreground">Allow borrowers to reserve titles from their portal.</p>
            </div>
            <input
              type="checkbox"
              checked={settings.allow_borrower_reservation ?? true}
              onChange={(e) => onUpdateSettings({ allow_borrower_reservation: e.target.checked })}
              className="rounded-sm text-primary h-5 w-5"
            />
          </div>

          <div className="p-4 bg-muted/50 rounded-xl border border-border/60 flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-foreground">Overdue Calculation Engine</p>
              <p className="text-2xs text-muted-foreground">Enable automatic fine assessment on circulation loans.</p>
            </div>
            <input
              type="checkbox"
              checked={settings.overdue_calculation_enabled ?? true}
              onChange={(e) => onUpdateSettings({ overdue_calculation_enabled: e.target.checked })}
              className="rounded-sm text-primary h-5 w-5"
            />
          </div>
        </div>
      </div>

      {/* 3. Active Librarians (Synchronized with Staff Management) */}
      <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
          <div>
            <h3 className="text-base font-bold text-foreground">Active Librarians</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Librarians are automatically assigned based on their Staff profile (Department = Library & Designation = Librarian).
            </p>
          </div>
          <Link
            to="/staff"
            className="text-xs font-semibold text-primary hover:text-primary transition"
          >
            Manage in Staff &rarr;
          </Link>
        </div>

        {/* Current Librarians */}
        <div className="space-y-2">
          {designatedLibrarians.length === 0 ? (
            <p className="text-xs text-muted-foreground py-3 bg-muted/50 rounded-xl text-center border border-border">
              No staff members are currently assigned with Department = Library and Designation = Librarian.
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {designatedLibrarians.map((lib) => (
                <div key={lib.id} className="p-3.5 bg-primary/10/50 border border-primary/30 rounded-xl flex items-center justify-between">
                  <div>
                    <p className="font-bold text-foreground text-xs">{lib.full_name}</p>
                    <p className="text-3xs text-muted-foreground mt-0.5">
                      @{lib.username} {lib.employee_id ? `• ${lib.employee_id}` : ''} {lib.email ? `• ${lib.email}` : ''}
                    </p>
                    {lib.designation_name && (
                      <span className="inline-block mt-1 px-2 py-0.5 bg-primary/15 text-primary text-[10px] font-semibold rounded">
                        {lib.designation_name} ({lib.department_name || 'Library'})
                      </span>
                    )}
                  </div>
                  <span className="px-2.5 py-1 bg-primary/10 text-primary border border-primary/30 rounded-lg text-2xs font-semibold">
                    Active
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
