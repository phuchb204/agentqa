import * as DropdownMenu from "@radix-ui/react-dropdown-menu";

import { CheckIcon, ChevronDownIcon } from "./Icons";

export interface SelectOption {
  value: string;
  label: string;
  description?: string;
  badge?: string;
  dotColor?: "build" | "plan" | "success" | "danger" | "warning";
}

export function SelectMenu({
  value,
  options,
  onChange,
  ariaLabel,
  nativeAriaLabel,
  placeholder = "Chọn…",
  variant = "default",
  side = "bottom",
  align = "start",
  testId,
  className = "",
  disabled = false,
}: {
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  ariaLabel: string;
  nativeAriaLabel?: string;
  placeholder?: string;
  variant?: "default" | "ghost" | "sidebar";
  side?: "top" | "bottom";
  align?: "start" | "end";
  testId?: string;
  className?: string;
  disabled?: boolean;
}) {
  const selected = options.find((opt) => opt.value === value);

  const dropdown = (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>
        <button
          type="button"
          className={`oc-select-trigger oc-select-trigger--${variant} ${className}`.trim()}
          aria-label={nativeAriaLabel ? undefined : ariaLabel}
          data-testid={testId}
          disabled={disabled}
        >
          <span className="oc-select-trigger__lead">
            {selected?.dotColor ? (
              <span className="oc-select-dot" data-tone={selected.dotColor} aria-hidden="true" />
            ) : null}
            <span className="oc-select-trigger__label" title={selected?.label ?? placeholder}>
              {selected ? selected.label : placeholder}
            </span>
          </span>
          <ChevronDownIcon size={13} className="oc-select-trigger__chevron" />
        </button>
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content className="oc-select-menu" side={side} align={align} sideOffset={6}>
          {options.map((opt) => {
            const isSelected = opt.value === value;
            return (
              <DropdownMenu.Item
                key={opt.value}
                className="oc-select-item"
                data-selected={isSelected ? "true" : "false"}
                data-testid={testId ? `${testId}-option-${opt.value}` : undefined}
                onSelect={() => onChange(opt.value)}
              >
                <span className="oc-select-item__lead">
                  <span className="oc-select-item__check" aria-hidden="true">
                    {opt.dotColor ? (
                      <span className="oc-select-dot" data-tone={opt.dotColor} />
                    ) : isSelected ? (
                      <CheckIcon size={13} />
                    ) : null}
                  </span>
                  <span className="oc-select-item__text">
                    <span className="oc-select-item__label">{opt.label}</span>
                    {opt.description ? (
                      <span className="oc-select-item__desc">{opt.description}</span>
                    ) : null}
                  </span>
                </span>
                <span className="oc-select-item__end">
                  {opt.badge ? <span className="badge mono">{opt.badge}</span> : null}
                  {opt.dotColor && isSelected ? (
                    <CheckIcon size={13} className="oc-select-item__tail-check" />
                  ) : null}
                </span>
              </DropdownMenu.Item>
            );
          })}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );

  if (!nativeAriaLabel) {
    return dropdown;
  }

  return (
    <span className="oc-select-wrap">
      <select
        className="oc-select-native-proxy"
        aria-label={nativeAriaLabel}
        tabIndex={-1}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {dropdown}
    </span>
  );
}
