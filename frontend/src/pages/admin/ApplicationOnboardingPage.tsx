import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { 
  ArrowLeft, ArrowRight, Check, Webhook, FileText, 
  GripVertical, Trash2, Plus, Eye, EyeOff
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useToast } from '@/hooks/use-toast'
import { cn } from '@/utils/cn'

type Step = 1 | 2 | 3 | 4

interface FormData {
  // Step 1
  name: string
  description: string
  integrationType: 'hex_iam' | 'api' | 'manual'
  // Step 2
  hexResourcePrefix: string
  riskLevel: 'low' | 'medium' | 'high' | 'critical'
  isSoxRelevant: boolean
  isPciRelevant: boolean
  // Step 3
  entitlements: Array<{ name: string; code: string; actions: string[]; isPrivileged: boolean }>
  // Step 4
  requiresManagerApproval: boolean
  requiresOwnerApproval: boolean
  requiresSecurityApproval: boolean
  certificationFrequencyDays: number
}

const initialFormData: FormData = {
  name: '',
  description: '',
  integrationType: 'hex_iam',
  hexResourcePrefix: '',
  riskLevel: 'medium',
  isSoxRelevant: false,
  isPciRelevant: false,
  entitlements: [],
  requiresManagerApproval: true,
  requiresOwnerApproval: true,
  requiresSecurityApproval: false,
  certificationFrequencyDays: 90,
}

export default function ApplicationOnboardingPage() {
  const navigate = useNavigate()
  const { toast } = useToast()
  const [step, setStep] = useState<Step>(1)
  const [formData, setFormData] = useState<FormData>(initialFormData)
  const [newEntitlement, setNewEntitlement] = useState({ name: '', code: '', actions: '', isPrivileged: false })

  const steps = [
    { num: 1, label: 'Initial Setup' },
    { num: 2, label: 'HEX IAM Config' },
    { num: 3, label: 'Entitlements' },
    { num: 4, label: 'Workflow' },
  ]

  const handleNext = () => {
    if (step < 4) setStep((step + 1) as Step)
  }

  const handleBack = () => {
    if (step > 1) setStep((step - 1) as Step)
  }

  const addEntitlement = () => {
    if (!newEntitlement.name || !newEntitlement.code) return
    setFormData({
      ...formData,
      entitlements: [...formData.entitlements, {
        ...newEntitlement,
        actions: newEntitlement.actions.split(',').map(a => a.trim()).filter(Boolean)
      }]
    })
    setNewEntitlement({ name: '', code: '', actions: '', isPrivileged: false })
  }

  const removeEntitlement = (index: number) => {
    setFormData({
      ...formData,
      entitlements: formData.entitlements.filter((_, i) => i !== index)
    })
  }

  const handleSubmit = () => {
    toast({ title: 'Application created successfully' })
    navigate('/applications')
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Onboard New Application</h2>
        <p className="text-muted-foreground">Register a new application for access management</p>
      </div>

      {/* Progress Steps */}
      <div className="flex items-center justify-between mb-8">
        {steps.map((s, i) => (
          <div key={s.num} className="flex items-center">
            <div className="flex flex-col items-center">
              <div className={cn(
                "flex items-center justify-center w-10 h-10 rounded-full text-sm font-bold",
                step >= s.num 
                  ? "bg-primary text-white" 
                  : "bg-gray-200 text-gray-500"
              )}>
                {step > s.num ? <Check className="h-5 w-5" /> : s.num}
              </div>
              <p className={cn(
                "mt-2 text-sm font-medium",
                step >= s.num ? "text-primary" : "text-gray-500"
              )}>{s.label}</p>
            </div>
            {i < steps.length - 1 && (
              <div className={cn(
                "flex-1 h-0.5 mx-4 mt-[-24px]",
                step > s.num ? "bg-primary" : "bg-gray-200"
              )} />
            )}
          </div>
        ))}
      </div>

      {/* Step 1: Initial Setup */}
      {step === 1 && (
        <Card>
          <CardHeader>
            <CardTitle>Application Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <label className="text-sm font-medium">Application Name</label>
              <Input
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="e.g., Core Banking System"
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Description</label>
              <textarea
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                className="w-full min-h-[120px] rounded-md border p-3"
                placeholder="Describe the application's purpose..."
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Integration Type</label>
              <div className="grid grid-cols-3 gap-4">
                {[
                  { value: 'hex_iam', label: 'HEX IAM', icon: '🔐', desc: 'Automatic via HEX IAM' },
                  { value: 'api', label: 'API Integration', icon: '🔗', desc: 'Custom API connector' },
                  { value: 'manual', label: 'Manual', icon: '📝', desc: 'Manual provisioning' },
                ].map((type) => (
                  <div
                    key={type.value}
                    onClick={() => setFormData({ ...formData, integrationType: type.value as any })}
                    className={cn(
                      "cursor-pointer rounded-lg border-2 p-4 text-center transition-all",
                      formData.integrationType === type.value
                        ? "border-primary bg-primary/5"
                        : "border-gray-200 hover:border-gray-300"
                    )}
                  >
                    <div className="text-3xl mb-2">{type.icon}</div>
                    <p className="font-semibold text-sm">{type.label}</p>
                    <p className="text-xs text-muted-foreground">{type.desc}</p>
                  </div>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Step 2: HEX IAM Configuration */}
      {step === 2 && (
        <Card>
          <CardHeader>
            <CardTitle>HEX IAM Integration</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <label className="text-sm font-medium">HEX IAM Resource Prefix</label>
              <Input
                value={formData.hexResourcePrefix}
                onChange={(e) => setFormData({ ...formData, hexResourcePrefix: e.target.value })}
                placeholder="e.g., core_banking"
              />
              <p className="text-xs text-muted-foreground">
                Used to identify resources in HEX IAM policies
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Risk Level</label>
              <div className="grid grid-cols-4 gap-2">
                {(['low', 'medium', 'high', 'critical'] as const).map((level) => (
                  <button
                    key={level}
                    onClick={() => setFormData({ ...formData, riskLevel: level })}
                    className={cn(
                      "py-2 px-4 rounded-lg border text-sm font-medium capitalize",
                      formData.riskLevel === level
                        ? level === 'critical' ? 'bg-red-100 border-red-500 text-red-700'
                        : level === 'high' ? 'bg-orange-100 border-orange-500 text-orange-700'
                        : level === 'medium' ? 'bg-yellow-100 border-yellow-500 text-yellow-700'
                        : 'bg-green-100 border-green-500 text-green-700'
                        : 'border-gray-200 hover:border-gray-300'
                    )}
                  >
                    {level}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-4">
              <label className="text-sm font-medium">Compliance Requirements</label>
              <div className="space-y-3">
                <label className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={formData.isSoxRelevant}
                    onChange={(e) => setFormData({ ...formData, isSoxRelevant: e.target.checked })}
                    className="rounded"
                  />
                  <div>
                    <p className="font-medium text-sm">SOX Relevant</p>
                    <p className="text-xs text-muted-foreground">Subject to Sarbanes-Oxley compliance</p>
                  </div>
                </label>
                <label className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={formData.isPciRelevant}
                    onChange={(e) => setFormData({ ...formData, isPciRelevant: e.target.checked })}
                    className="rounded"
                  />
                  <div>
                    <p className="font-medium text-sm">PCI-DSS Relevant</p>
                    <p className="text-xs text-muted-foreground">Handles payment card data</p>
                  </div>
                </label>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Step 3: Entitlements */}
      {step === 3 && (
        <Card>
          <CardHeader>
            <CardTitle>Define Entitlements</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-2 gap-6">
              {/* Entitlements List */}
              <div className="space-y-3">
                <h4 className="font-medium text-sm">Application Entitlements</h4>
                {formData.entitlements.length === 0 ? (
                  <p className="text-sm text-muted-foreground p-4 border rounded-lg">
                    No entitlements defined yet
                  </p>
                ) : (
                  <div className="space-y-2">
                    {formData.entitlements.map((ent, i) => (
                      <div key={i} className="flex items-center gap-3 p-3 border rounded-lg">
                        <GripVertical className="h-4 w-4 text-gray-400" />
                        <div className="flex-1">
                          <p className="font-medium text-sm">{ent.name}</p>
                          <p className="text-xs text-muted-foreground">{ent.code}</p>
                        </div>
                        {ent.isPrivileged && (
                          <span className="px-2 py-0.5 text-xs bg-red-100 text-red-700 rounded-full">
                            Privileged
                          </span>
                        )}
                        <Button variant="ghost" size="icon" onClick={() => removeEntitlement(i)}>
                          <Trash2 className="h-4 w-4 text-red-500" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Add Entitlement Form */}
              <div className="space-y-4 p-4 border rounded-lg bg-gray-50">
                <h4 className="font-medium text-sm">Add New Entitlement</h4>
                <Input
                  value={newEntitlement.name}
                  onChange={(e) => setNewEntitlement({ ...newEntitlement, name: e.target.value })}
                  placeholder="Entitlement Name"
                />
                <Input
                  value={newEntitlement.code}
                  onChange={(e) => setNewEntitlement({ ...newEntitlement, code: e.target.value })}
                  placeholder="Entitlement Code (e.g., LOAN_APPROVE)"
                />
                <Input
                  value={newEntitlement.actions}
                  onChange={(e) => setNewEntitlement({ ...newEntitlement, actions: e.target.value })}
                  placeholder="Actions (comma-separated: read, write, approve)"
                />
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={newEntitlement.isPrivileged}
                    onChange={(e) => setNewEntitlement({ ...newEntitlement, isPrivileged: e.target.checked })}
                    className="rounded"
                  />
                  <span className="text-sm">Privileged Access</span>
                </label>
                <Button onClick={addEntitlement} className="w-full">
                  <Plus className="h-4 w-4 mr-2" /> Add Entitlement
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Step 4: Workflow */}
      {step === 4 && (
        <Card>
          <CardHeader>
            <CardTitle>Approval Workflow & Certification</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-4">
              <h4 className="font-medium">Approval Requirements</h4>
              <div className="space-y-3">
                {[
                  { key: 'requiresManagerApproval', label: "Manager Approval", desc: "Requester's direct manager" },
                  { key: 'requiresOwnerApproval', label: "Application Owner", desc: "Business or technical owner" },
                  { key: 'requiresSecurityApproval', label: "Security Review", desc: "IT Security team approval" },
                ].map((item) => (
                  <div key={item.key} className="flex items-center justify-between p-4 border rounded-lg">
                    <div>
                      <p className="font-medium text-sm">{item.label}</p>
                      <p className="text-xs text-muted-foreground">{item.desc}</p>
                    </div>
                    <button
                      onClick={() => setFormData({ ...formData, [item.key]: !formData[item.key as keyof FormData] })}
                      className={cn(
                        "relative w-11 h-6 rounded-full transition-colors",
                        formData[item.key as keyof FormData] ? "bg-primary" : "bg-gray-200"
                      )}
                    >
                      <span className={cn(
                        "absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full transition-transform",
                        formData[item.key as keyof FormData] && "translate-x-5"
                      )} />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Certification Frequency</label>
              <select
                value={formData.certificationFrequencyDays}
                onChange={(e) => setFormData({ ...formData, certificationFrequencyDays: Number(e.target.value) })}
                className="w-full rounded-md border p-2"
              >
                <option value={30}>Monthly (30 days)</option>
                <option value={90}>Quarterly (90 days)</option>
                <option value={180}>Semi-Annual (180 days)</option>
                <option value={365}>Annual (365 days)</option>
              </select>
            </div>

            <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
              <h4 className="font-medium text-blue-800 mb-2">Summary</h4>
              <ul className="text-sm text-blue-700 space-y-1">
                <li>• Application: <strong>{formData.name || 'Not specified'}</strong></li>
                <li>• Integration: <strong>{formData.integrationType}</strong></li>
                <li>• Risk Level: <strong>{formData.riskLevel}</strong></li>
                <li>• Entitlements: <strong>{formData.entitlements.length}</strong></li>
              </ul>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Navigation */}
      <div className="flex justify-between">
        <Button variant="outline" onClick={step === 1 ? () => navigate(-1) : handleBack}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          {step === 1 ? 'Cancel' : 'Back'}
        </Button>
        
        {step < 4 ? (
          <Button onClick={handleNext}>
            Next <ArrowRight className="h-4 w-4 ml-2" />
          </Button>
        ) : (
          <Button onClick={handleSubmit}>
            <Check className="h-4 w-4 mr-2" /> Create Application
          </Button>
        )}
      </div>
    </div>
  )
}
