import { toast } from 'sonner'

const showToast = {
  success: (message, options) => toast.success(message, options),
  error: (message, options) => toast.error(message, options),
  warning: (message, options) => toast.warning(message, options),
  info: (message, options) => toast.info(message, options),
  loading: (message, options) => toast.loading(message, options),
  promise: (promise, messages) => toast.promise(promise, messages),
  dismiss: (id) => toast.dismiss(id),
}

export default showToast
