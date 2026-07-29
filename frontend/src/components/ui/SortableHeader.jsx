import React from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown } from 'lucide-react';
import { TableHead } from './table';

export const SortableHeader = ({ 
  column, 
  label, 
  sortConfig, 
  onSort,
  className = ""
}) => {
  const isSorted = sortConfig?.key === column;
  const direction = sortConfig?.direction;

  const handleClick = () => {
    let newDirection = 'asc';
    if (isSorted) {
      if (direction === 'asc') {
        newDirection = 'desc';
      } else if (direction === 'desc') {
        newDirection = null; // Reset sort
      }
    }
    onSort(newDirection ? { key: column, direction: newDirection } : null);
  };

  return (
    <TableHead 
      className={`cursor-pointer hover:bg-stone-50 select-none ${className}`}
      onClick={handleClick}
      data-testid={`sort-header-${column}`}
    >
      <div className="flex items-center gap-1">
        <span>{label}</span>
        {isSorted ? (
          direction === 'asc' ? (
            <ArrowUp className="w-4 h-4 text-lime-600" />
          ) : (
            <ArrowDown className="w-4 h-4 text-lime-600" />
          )
        ) : (
          <ArrowUpDown className="w-4 h-4 text-stone-300" />
        )}
      </div>
    </TableHead>
  );
};

// Helper function to sort data
export const sortData = (data, sortConfig) => {
  if (!sortConfig || !sortConfig.key) return data;

  return [...data].sort((a, b) => {
    let aVal = a[sortConfig.key];
    let bVal = b[sortConfig.key];

    // Handle nested properties
    if (sortConfig.key.includes('.')) {
      const keys = sortConfig.key.split('.');
      aVal = keys.reduce((obj, key) => obj?.[key], a);
      bVal = keys.reduce((obj, key) => obj?.[key], b);
    }

    // Handle null/undefined
    if (aVal == null) return sortConfig.direction === 'asc' ? 1 : -1;
    if (bVal == null) return sortConfig.direction === 'asc' ? -1 : 1;

    // Handle dates
    if (sortConfig.key.includes('date') || sortConfig.key.includes('Date')) {
      aVal = new Date(aVal).getTime();
      bVal = new Date(bVal).getTime();
    }

    // Handle strings
    if (typeof aVal === 'string' && typeof bVal === 'string') {
      aVal = aVal.toLowerCase();
      bVal = bVal.toLowerCase();
    }

    if (aVal < bVal) return sortConfig.direction === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortConfig.direction === 'asc' ? 1 : -1;
    return 0;
  });
};

// Helper function to filter data based on search
export const filterData = (data, searchTerm, searchFields) => {
  if (!searchTerm || !searchTerm.trim()) return data;

  const term = searchTerm.toLowerCase().trim();
  
  return data.filter(item => {
    return searchFields.some(field => {
      let value = item[field];
      
      // Handle nested properties
      if (field.includes('.')) {
        const keys = field.split('.');
        value = keys.reduce((obj, key) => obj?.[key], item);
      }
      
      if (value == null) return false;
      return String(value).toLowerCase().includes(term);
    });
  });
};

export default SortableHeader;
